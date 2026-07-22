from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter
from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from rest_framework import status
from rest_framework.generics import (
    DestroyAPIView,
    ListAPIView,
    ListCreateAPIView,
    RetrieveAPIView,
    get_object_or_404,
)
from rest_framework.response import Response
from rest_framework.views import APIView

from relink_backend.artifacts.models import (
    Issue,
    PossiblePRIssueLink,
    PullRequest,
    PullRequestIssueLink,
)
from relink_backend.artifacts.paginations import (
    PossiblePullRequestsIssueLinkPagination,
    PullRequestIssueLinkPagination,
)
from relink_backend.artifacts.serializers import (
    AdvancedIssueSerializer,
    BasicIssueSerializer,
    BasicPullRequestSerializer,
    PossiblePRIssueLinkCreateSerializer,
    PullRequestIssueLinkCreateSerializer,
)
from relink_backend.artifacts.utils import link_pr_with_issues
from relink_backend.repositories.models import Repository
from relink_backend.utils.graph_builder.builder import GraphBuilder

"""
{
    prId: Integer,
    prTitle: Char,
    issues: [
        {id: Char, title: Char},
        {id: Char, title: Char},
        {id: Char, title: Char},
    ]
}
"""


class RepositoryArtifactListAPIView(ListAPIView):
    filter_backends = (DjangoFilterBackend,)

    def get_queryset(self):
        repository = self._get_repository()

        if repository.platform != Repository.RepositoryPlatform.JIRA:
            return repository.pull_requests.all()

        search_param = self.request.query_params.get("key")
        return repository.issues.filter(key=search_param) if search_param else repository.issues.all()

    def get_serializer_class(self):
        repository = self._get_repository()
        return (
            BasicIssueSerializer
            if repository.platform == Repository.RepositoryPlatform.JIRA
            else BasicPullRequestSerializer
        )

    def _get_repository(self):
        return get_object_or_404(
            Repository, project_id=self.kwargs.get("projectId"), id=self.kwargs.get("repositoryId")
        )


class PullRequestIssueLinkListAPIView(ListAPIView):
    pagination_class = PullRequestIssueLinkPagination

    def get_queryset(self):
        queryset = (
            PullRequest.objects.filter(repository_id=self.kwargs.get("repositoryId"), links__isnull=False)
            .prefetch_related("links__issue", "commits")
            .distinct()
            .order_by("-links__link_date")
        )
        if self.request.query_params.get("title"):
            queryset = queryset.filter(title__icontains=self.request.query_params.get("title"))
        if self.request.query_params.get("creator"):
            queryset = queryset.filter(links__created_by__icontains=self.request.query_params.get("creator"))

        return queryset

    def get(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        data = []
        for pull_request in page:
            serializer = BasicPullRequestSerializer(pull_request)
            pull_request_data = serializer.data
            issues = []
            pull_request_data["link_date"] = pull_request.links.first().link_date
            pull_request_data["link_creator"] = pull_request.links.first().created_by
            for link in pull_request.links.all():
                serializer = BasicIssueSerializer(link.issue)
                issue_data = serializer.data
                issues.append(issue_data)

            pull_request_data["issues"] = issues
            data.append(pull_request_data)
        return self.get_paginated_response(data)


class PullRequestIssueLinkCreateAPIView(APIView):
    def post(self, request, *args, **kwargs):
        serializer = PullRequestIssueLinkCreateSerializer(data=self.request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.data

        pull_request = get_object_or_404(PullRequest, id=data.get("pull_request"))
        issue_ids = data.get("issues")
        ranks = data.get("ranks")

        try:
            with transaction.atomic():
                if PullRequestIssueLink.objects.filter(pull_request=pull_request).exists():
                    raise Exception("The link you attempted to establish already exists. Please refresh the page.")
                if not PossiblePRIssueLink.objects.filter(pull_request=pull_request).exists():
                    raise Exception(
                        "The link you attempted to establish has been ignored by some other user. Please refresh the"
                        " page."
                    )

                for i in range(len(issue_ids)):
                    issue = Issue.objects.get(id=issue_ids[i], possible_links__pull_request_id=pull_request.id)
                    suggested_by_user = issue.possible_links.get(pull_request_id=pull_request.id).suggested_by_user
                    PullRequestIssueLink.objects.create(
                        pull_request=pull_request,
                        issue=issue,
                        link_date=timezone.now(),
                        is_relinked=True,
                        created_by=self.request.user.email,
                        rank=ranks[i],
                        suggested_by_user=suggested_by_user,
                    )
                PossiblePRIssueLink.objects.filter(pull_request_id=pull_request.id).delete()
                issues = Issue.objects.filter(id__in=issue_ids, links__pull_request_id=pull_request.id)
                link_pr_with_issues(pull_request, issues)

        except Exception as e:
            return Response(
                {"message": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response({"message": "Link is successfully established."}, status=status.HTTP_201_CREATED)


class PullRequestIssueLinkRetrieveAPIView(RetrieveAPIView):
    def get(self, request, *args, **kwargs):
        builder = GraphBuilder(self.kwargs.get("repositoryId"), self.kwargs.get("prId"))
        return Response(status=status.HTTP_200_OK, data=builder.create_network_graph())


class PossiblePullRequestIssueLinkListCreateAPIView(ListCreateAPIView):
    pagination_class = PossiblePullRequestsIssueLinkPagination
    filter_backends = (DjangoFilterBackend, OrderingFilter)
    filterset_fields = ("pr_id", "status")
    ordering_fields = ("pr_id", "title", "created_at", "closed_at", "confidence_level")
    ordering = ("-confidence_level")

    def get_serializer_class(self):
        return PossiblePRIssueLinkCreateSerializer

    def get_queryset(self):
        queryset = (
            PullRequest.objects.filter(
                links__isnull=True,
                possible_links__isnull=False,
                possible_links__is_removed=False,
                repository__project_id=self.kwargs.get("projectId"),
                repository_id=self.kwargs.get("repositoryId"),
            )
            .prefetch_related("possible_links__issue")
            .distinct()
            .annotate(confidence_level=Max("possible_links__confidence_level"))
        )
        if self.request.query_params.get("title"):
            queryset = queryset.filter(title__icontains=self.request.query_params.get("title"))
        if self.request.query_params.get("created_by"):
            queryset = queryset.filter(created_by__icontains=self.request.query_params.get("created_by"))
        if self.request.query_params.get("target_branch"):
            queryset = queryset.filter(target_branch__icontains=self.request.query_params.get("target_branch"))

        return queryset

    def get(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)

        data = []
        for pull_request in page:
            serializer = BasicPullRequestSerializer(pull_request)
            pr_data = serializer.data
            pr_data["possible_links"] = []

            for link in pull_request.possible_links.all():
                serializer = AdvancedIssueSerializer(link.issue)
                issue_data = serializer.data
                issue_data["confidence_level"] = link.confidence_level
                pr_data["possible_links"].append(issue_data)

            data.append(pr_data)
        return self.get_paginated_response(data)

    def perform_create(self, serializer):
        serializer.save(confidence_level=100, suggested_by_user=True)


class PossiblePullRequestIssueLinkDeleteAPIView(DestroyAPIView):
    def destroy(self, request, *args, **kwargs):
        pull_request = get_object_or_404(
            PullRequest,
            repository__project_id=self.kwargs.get("projectId"),
            repository_id=self.kwargs.get("repositoryId"),
            id=self.kwargs.get("pullRequestId"),
        )
        PossiblePRIssueLink.objects.filter(pull_request_id=pull_request.id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
