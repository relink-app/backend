import csv
import os
import re
import time

from django.db import transaction
from djqscsv import write_csv
from rest_framework.generics import get_object_or_404

from config import celery_app
from relink_backend.artifacts.models import (
    Issue,
    PossiblePRIssueLink,
    PullRequest,
    PullRequestIssueLink,
)
from relink_backend.artifacts.utils import validate_confidence_level
from relink_backend.projects.models import Project
from relink_backend.projects.utils import get_issue_key_pattern
from relink_backend.utils.link_recovery.text_similarity import SimilarityCalculator
from relink_backend.utils.retrieval.const import RETRIEVAL_MAPPING


@celery_app.task(name="project.fetch_repository_data", soft_time_limit=86400)
def fetch_repository_data(project_id, requested_by):
    project = get_object_or_404(Project.objects.all(), id=project_id)
    repositories = project.repositories.all()
    with transaction.atomic():
        for repository in repositories:
            retrieval_class_type = RETRIEVAL_MAPPING[repository.platform]
            retrieval = retrieval_class_type(repository=repository)
            retrieval.fetch()

        project.active_step = 1
        project.save()

    detect_already_linked_prs(project_id, requested_by)


@celery_app.task(name="project.detect_already_linked_prs", soft_time_limit=86400)
def detect_already_linked_prs(project_id, requested_by):
    issue_key_pattern = get_issue_key_pattern(project_id) + r"-\d+"
    queryset = PullRequest.objects.filter(title__regex=issue_key_pattern, repository__project_id=project_id)
    with transaction.atomic():
        for pr in queryset:
            matches = re.findall(issue_key_pattern, pr.title)
            for issue_key in matches:
                issue = Issue.objects.filter(key=issue_key, repository__project_id=project_id)
                if issue.exists():
                    PullRequestIssueLink.objects.get_or_create(
                        pull_request=pr,
                        issue=issue.first(),
                        link_date=pr.created_at,  # Assume that PR was linked to the issue at the creation of itself.
                        created_by=pr.created_by,
                    )
        project = get_object_or_404(Project.objects.all(), id=project_id)
        project.active_step = 2
        project.save()

    detect_possible_links(project_id, requested_by)


@celery_app.task(name="project.detect_possible_links", soft_time_limit=86400)
@transaction.atomic
def detect_possible_links(project_id, requested_by):
    prs = PullRequest.objects.filter(links__isnull=True, repository__project_id=project_id).values(
        "id", "pr_id", "title", "created_by", "created_at", "closed_by", "closed_at", "source_branch", "target_branch"
    )
    timestamp = int(time.time())
    data_dir = os.path.join(os.getcwd(), "data")
    if not os.path.exists(data_dir):
        os.mkdir(data_dir)
    pr_src = os.path.join(os.getcwd(), f"data/{project_id}_pr_{timestamp}.csv")
    issue_src = os.path.join(os.getcwd(), f"data/{project_id}_issue_{timestamp}.csv")
    model_src = os.path.join(os.getcwd(), "relink_backend/utils/link_recovery/GoogleNews-vectors-negative300.bin.gz")
    result_src = os.path.join(os.getcwd(), f"data/{project_id}_result_{timestamp}.csv")

    with open(pr_src, "wb") as csv_file:
        write_csv(prs, csv_file)

    issues = Issue.objects.filter(repository__project_id=project_id).values(
        "id", "issue_id", "key", "summary", "created_at", "resolved_at", "assignee", "reporter"
    )
    with open(issue_src, "wb") as csv_file:
        write_csv(issues, csv_file)

    sc = SimilarityCalculator(pr_src=pr_src, issue_src=issue_src, model_path=model_src)
    sc.generate_top_sims_csv(result_src)

    with open(result_src) as csvfile:
        reader = csv.reader(csvfile)
        next(reader)  # skip header row
        for row in reader:
            pr_id = row[0]
            for i in range(1, len(row), 2):
                confidence_level = int(float(row[i + 1]) * 100)
                validated_confidence_level = validate_confidence_level(confidence_level)
                PossiblePRIssueLink.objects.create(
                    pull_request_id=pr_id,
                    issue_id=row[i],
                    confidence_level=validated_confidence_level,
                )

    project = get_object_or_404(Project.objects.all(), id=project_id)
    project.active_step = 3
    project.save()
