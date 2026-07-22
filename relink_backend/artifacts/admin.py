from django.contrib import admin

from relink_backend.artifacts.models import (
    Commit,
    Issue,
    PossiblePRIssueLink,
    PullRequest,
    PullRequestIssueLink,
)


class PullRequestAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "project",
        "repository",
        "created_at",
        "closed_at",
        "status",
    )
    list_filter = (
        "repository",
        "status",
    )

    def project(self, obj):
        return obj.repository.project


class CommitAdmin(admin.ModelAdmin):
    list_display = (
        "pull_request",
        "author",
    )


class IssueAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "project",
        "repository",
        "key",
        "created_at",
        "updated_at",
    )
    list_filter = ("repository",)

    def project(self, obj):
        return obj.repository.project


class PullRequestIssueLinkAdmin(admin.ModelAdmin):
    list_display = (
        "pull_request",
        "issue",
        "is_relinked",
        "rank",
        "reciprocal_rank",
        "link_date",
    )
    search_fields = ("pull_request__title", "issue__key")


class PossiblePRIssueLinkAdmin(admin.ModelAdmin):
    list_display = ("pull_request", "issue", "confidence_level", "created_at")
    search_fields = ("pull_request__title", "issue__key")


admin.site.register(PullRequest, PullRequestAdmin)
admin.site.register(Commit, CommitAdmin)
admin.site.register(Issue, IssueAdmin)
admin.site.register(PullRequestIssueLink, PullRequestIssueLinkAdmin)
admin.site.register(PossiblePRIssueLink, PossiblePRIssueLinkAdmin)
