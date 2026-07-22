import factory
import pytz

from relink_backend.artifacts.models import (
    Commit,
    Issue,
    PossiblePRIssueLink,
    PullRequest,
    PullRequestIssueLink,
)
from relink_backend.repositories.tests.factories import RepositoryFactory


class PullRequestFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = PullRequest

    pr_id = factory.Sequence(lambda n: n + 1)
    repository = factory.SubFactory(RepositoryFactory)
    title = factory.Sequence(lambda n: "Pull Request %03d" % n)
    description = factory.Faker("paragraph")
    created_by = factory.Faker("email")
    created_at = factory.Faker("date_time", tzinfo=pytz.UTC)
    closed_by = factory.Faker("email")
    closed_at = factory.Faker("date_time", tzinfo=pytz.UTC)
    url = factory.Faker("url")
    status = factory.Iterator([choice[0] for choice in PullRequest.PullRequestStatus.choices])
    source_branch = factory.Faker("word")
    target_branch = factory.Faker("word")


class CommitFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Commit

    commit_id = factory.Sequence(lambda n: f"commit-{n}")
    pull_request = factory.SubFactory(PullRequestFactory)
    author = factory.Faker("email")
    committer = factory.Faker("email")
    comment = factory.Faker("sentence")


class IssueFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Issue

    issue_id = factory.Sequence(lambda n: n + 1)
    repository = factory.SubFactory(RepositoryFactory)
    url = factory.Faker("url")
    key = factory.Faker("word")
    summary = factory.Faker("sentence")
    created_at = factory.Faker("date_time", tzinfo=pytz.UTC)
    updated_at = factory.Faker("date_time", tzinfo=pytz.UTC)
    resolved_at = factory.Faker("date_time", tzinfo=pytz.UTC)
    assignee = factory.Faker("email")
    reporter = factory.Faker("email")


class PullRequestIssueLinkFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = PullRequestIssueLink

    pull_request = factory.SubFactory(PullRequestFactory)
    issue = factory.SubFactory(IssueFactory)
    link_date = factory.Faker("date_time", tzinfo=pytz.UTC)
    created_by = factory.Faker("email")
    is_relinked = factory.Faker("boolean")
    rank = factory.Faker("random_int", min=1, max=5)
    suggested_by_user = factory.Faker("boolean")


class PossiblePRIssueLinkFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = PossiblePRIssueLink

    pull_request = factory.SubFactory(PullRequestFactory)
    issue = factory.SubFactory(IssueFactory)
    confidence_level = factory.Faker("random_int", min=0, max=100)
    created_at = factory.Faker("date_time", tzinfo=pytz.UTC)
    suggested_by_user = factory.Faker("boolean")
