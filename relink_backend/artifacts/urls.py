from django.urls import path

from relink_backend.artifacts.views import (
    PossiblePullRequestIssueLinkDeleteAPIView,
    PossiblePullRequestIssueLinkListCreateAPIView,
    PullRequestIssueLinkCreateAPIView,
    PullRequestIssueLinkListAPIView,
    PullRequestIssueLinkRetrieveAPIView,
    RepositoryArtifactListAPIView,
)

app_name = "artifacts"
urlpatterns = [
    path(
        "projects/<int:projectId>/repositories/<int:repositoryId>/artifacts/",
        RepositoryArtifactListAPIView.as_view(),
        name="repository-artifacts-list",
    ),
    path(
        "projects/<int:projectId>/repositories/<int:repositoryId>/links/",
        PullRequestIssueLinkListAPIView.as_view(),
        name="links-list",
    ),
    path(
        "projects/<int:projectId>/repositories/<int:repositoryId>/relink/",
        PullRequestIssueLinkCreateAPIView.as_view(),
        name="links-create",
    ),
    path(
        "projects/<int:projectId>/repositories/<int:repositoryId>/links/<int:prId>/",
        PullRequestIssueLinkRetrieveAPIView.as_view(),
        name="links-detail",
    ),
    path(
        "projects/<int:projectId>/repositories/<int:repositoryId>/possible-links/",
        PossiblePullRequestIssueLinkListCreateAPIView.as_view(),
        name="possible-links-list-create",
    ),
    path(
        "projects/<int:projectId>/repositories/<int:repositoryId>/possible-links/<int:pullRequestId>/",
        PossiblePullRequestIssueLinkDeleteAPIView.as_view(),
        name="possible-links-delete",
    ),
]
