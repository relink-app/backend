import re

import pandas as pd
from django.db.models import Q
from djqscsv import write_csv
from rest_framework.generics import get_object_or_404

from relink_backend.artifacts.models import Issue, PullRequest
from relink_backend.repositories.models import Repository

MODEL_MAPPING = {
    "Issue": Issue,
    "PullRequest": PullRequest,
}
ISSUE_KEY_PATTERN = r"WFLY-\d+"


def queryset_to_csv(repository_id, model_name, *args):
    repository = get_object_or_404(Repository.objects.all(), id=repository_id)
    model = MODEL_MAPPING[model_name]
    queryset = model.objects.filter(repository=repository).values(*args)
    if model_name == "PullRequest":
        for el in queryset:
            el["title"] = re.sub(ISSUE_KEY_PATTERN, "", el["title"])
    with open(f"./{model_name.lower()}.csv", "wb") as csv_file:
        write_csv(queryset, csv_file)


def detect_links(repository_id):
    repository = get_object_or_404(Repository.objects.all(), id=repository_id)
    q_obj = Q(title__regex=ISSUE_KEY_PATTERN)
    queryset = PullRequest.objects.filter(q_obj, repository=repository).values("pr_id", "title")
    result = []
    for pr in queryset:
        pr_result = {"pr_id": pr["pr_id"], "issue_ids": []}
        matches = re.findall(ISSUE_KEY_PATTERN, pr["title"])
        for issue_key in matches:
            issue_qs = Issue.objects.filter(key=issue_key).values_list("issue_id", flat=True)
            if len(issue_qs) > 0:
                pr_result["issue_ids"].extend(issue_qs)
        result.append(pr_result)
    return result


def calculate_precision_recall(repository_id):
    ground_truths = detect_links(repository_id)
    df = pd.read_csv("relink_backend/utils/link_recovery/top_sims_30k_with_heuristics.csv")
    tp = 0
    fp = 0
    fn = 0
    for pr in ground_truths:
        recommended_issues = df[df["Pull Request ID"] == pr["pr_id"]][
            ["Issue ID 1", "Issue ID 2", "Issue ID 3", "Issue ID 4", "Issue ID 5"]
        ].to_numpy()

        if recommended_issues.size == 0:
            continue

        recommended_issues = recommended_issues[0]

        for issue in recommended_issues:
            if issue in pr["issue_ids"]:
                tp += 1
            else:
                fp += 1

        for issue in pr["issue_ids"]:
            if issue not in recommended_issues:
                fn += 1

    precision = tp / (tp + fp)
    recall = tp / (tp + fn)
    f1_score = (2 * precision * recall) / (precision + recall)

    print(f"Precision: {precision:.2f}")
    print(f"Recall: {recall:.2f}")
    print(f"F1 Score: {f1_score:.2f}")


def calculate_mrr(repository_id):
    ground_truths = detect_links(repository_id)
    df = pd.read_csv("relink_backend/utils/link_recovery/top_sims_30k_with_heuristics.csv")
    total_reciprocal_rank = 0
    for pr in ground_truths:
        recommended_issues = df[df["Pull Request ID"] == pr["pr_id"]][["Issue ID 1", "Issue ID 2"]].to_numpy()

        if recommended_issues.size == 0:
            continue

        recommended_issues = recommended_issues[0]

        for index, issue in enumerate(recommended_issues):
            if issue in pr["issue_ids"]:
                total_reciprocal_rank += 1 / (index + 1)
                break

    mean_reciprocal_rank = total_reciprocal_rank / len(ground_truths)
    print(f"MRR: {mean_reciprocal_rank:.2f}")


def calculate_accuracy(repository_id):
    ground_truths = detect_links(repository_id)
    df = pd.read_csv("relink_backend/utils/link_recovery/top_sims_30k_with_heuristics.csv")
    top_one = 0
    top_two = 0
    top_three = 0
    for pr in ground_truths:
        recommended_issues = df[df["Pull Request ID"] == pr["pr_id"]][
            ["Issue ID 1", "Issue ID 2", "Issue ID 3", "Issue ID 4", "Issue ID 5"]
        ].to_numpy()

        if recommended_issues.size == 0:
            continue

        recommended_issues = recommended_issues[0]

        for index, issue in enumerate(recommended_issues):
            if issue in pr["issue_ids"]:
                if index == 0:
                    top_one += 1
                    top_two += 1
                    top_three += 1
                elif index == 1:
                    top_two += 1
                    top_three += 1
                elif index == 2:
                    top_three += 1

    print(f"Top-1 Accuracy: {top_one / len(ground_truths):.2f}")
    print(f"Top-2 Accuracy: {top_two / len(ground_truths):.2f}")
    print(f"Top-3 Accuracy: {top_three / len(ground_truths):.2f}")
