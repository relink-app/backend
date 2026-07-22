from decimal import ROUND_UP, Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from model_utils.models import SoftDeletableModel

from relink_backend.repositories.models import Repository


class PullRequest(models.Model):
    class PullRequestStatus(models.TextChoices):
        ABANDONED = "abandoned"
        ACTIVE = "active"
        ALL = "all"
        COMPLETED = "completed"
        NOT_SET = "notSet"
        OPEN = "open"
        CLOSED = "closed"

    pr_id = models.IntegerField("Pull Request ID")
    repository = models.ForeignKey(
        Repository,
        verbose_name="Repository",
        on_delete=models.CASCADE,
        related_name="pull_requests",
    )
    title = models.CharField("Title", max_length=255)
    description = models.TextField("Description", blank=True)
    created_by = models.EmailField("Pull Request Creator")
    created_at = models.DateTimeField("Creation Date")
    closed_by = models.EmailField("Pull Request Closer", null=True)
    closed_at = models.DateTimeField("Closed Date", null=True)
    url = models.URLField("Pull Request URL")
    status = models.CharField("Status", max_length=255, choices=PullRequestStatus.choices)
    source_branch = models.CharField("Source Branch Name", max_length=255)
    target_branch = models.CharField("Target Branch Name", max_length=255)

    class Meta:
        ordering = [
            "-created_at",
        ]
        constraints = [models.UniqueConstraint(fields=["pr_id", "repository"], name="unique_pr_repo_pair")]

    def __str__(self):
        return f"{self.title}"


class Commit(models.Model):
    commit_id = models.CharField(max_length=255)
    pull_request = models.ForeignKey(
        PullRequest,
        verbose_name="Pull Request",
        on_delete=models.CASCADE,
        related_name="commits",
    )
    author = models.EmailField("Commit Author")
    committer = models.EmailField("Committer")
    comment = models.CharField("Commit Comment", max_length=255, null=True, blank=True)

    def __str__(self):
        return f"{self.comment} - {self.author}"


class Issue(models.Model):
    issue_id = models.IntegerField("Issue ID")
    repository = models.ForeignKey(
        Repository,
        verbose_name="Repository",
        on_delete=models.CASCADE,
        related_name="issues",
    )
    url = models.URLField("Issue URL")
    key = models.CharField(max_length=255)
    summary = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField("Creation Date")
    updated_at = models.DateTimeField("Update Date", null=True)
    resolved_at = models.DateTimeField("Resolved Date", null=True)
    assignee = models.EmailField("Assignee", null=True)
    reporter = models.EmailField("Issue Reporter", null=True)

    class Meta:
        verbose_name = "Issue"
        verbose_name_plural = "Issues"
        ordering = [
            "-created_at",
        ]
        constraints = [models.UniqueConstraint(fields=["issue_id", "repository"], name="unique_issue_repo_pair")]

    def __str__(self):
        return self.key


class PullRequestIssueLink(models.Model):
    pull_request = models.ForeignKey(
        PullRequest,
        verbose_name="Pull Request",
        on_delete=models.CASCADE,
        related_name="links",
    )
    issue = models.ForeignKey(
        Issue,
        verbose_name="Issue",
        on_delete=models.CASCADE,
        related_name="links",
    )
    link_date = models.DateTimeField("Link Date")
    created_by = models.EmailField("Created By", null=True)
    is_relinked = models.BooleanField("Is Relinked", default=False)
    rank = models.IntegerField(
        "Rank",
        validators=[MinValueValidator(limit_value=1), MaxValueValidator(limit_value=5)],
        null=True,
    )
    suggested_by_user = models.BooleanField("Suggested By User", default=False)

    class Meta:
        ordering = ["-link_date"]
        unique_together = ["pull_request", "issue"]

    def __str__(self):
        return f"{self.pull_request.pr_id} - {self.issue.key}"

    @property
    def reciprocal_rank(self):
        if not self.suggested_by_user:
            return Decimal(1 / self.rank).quantize(Decimal(".001"), rounding=ROUND_UP) if self.rank else None
        return 0


class PossiblePRIssueLink(SoftDeletableModel):
    pull_request = models.ForeignKey(
        PullRequest,
        verbose_name="Pull Request",
        on_delete=models.CASCADE,
        related_name="possible_links",
    )
    issue = models.ForeignKey(
        Issue,
        verbose_name="Issue",
        on_delete=models.CASCADE,
        related_name="possible_links",
    )
    confidence_level = models.IntegerField(
        "Confidence Level", validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    created_at = models.DateTimeField("Creation Date", auto_now_add=True)
    suggested_by_user = models.BooleanField("Suggested By User", default=False)

    class Meta:
        unique_together = ["pull_request", "issue"]
        ordering = [
            "-confidence_level",
        ]

    def __str__(self):
        return f"{self.pull_request.title} - {self.issue.key}"
