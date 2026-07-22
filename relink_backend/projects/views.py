from datetime import datetime, timedelta

from dateutil.relativedelta import relativedelta
from django.db import IntegrityError
from django.db.models import Case, Count, F, Q, When
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from relink_backend.artifacts.models import Issue, PullRequest, PullRequestIssueLink
from relink_backend.projects.models import Project, ProjectRole
from relink_backend.projects.serializers import ProjectRoleSerializer, ProjectSerializer
from relink_backend.projects.tasks import fetch_repository_data
from relink_backend.projects.utils import (
    get_line_chart_data,
    get_ml_statistics,
    get_pie_chart_data,
    get_user_projects,
)
from relink_backend.users.models import User


class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectSerializer

    def get_queryset(self):
        return get_user_projects(self.request.user)

    def list(self, request, *args, **kwargs):
        user_projects = self.get_queryset().annotate(user_role=F("roles__project_role"))
        serializer = self.get_serializer(user_projects, many=True)
        data = serializer.data
        return Response(data)

    def retrieve(self, request, *args, **kwargs):
        project = self.get_object()
        serializer = self.get_serializer(project)
        data = serializer.data
        data["user_role"] = project.roles.get(user=request.user).project_role
        data["number_of_issues"] = Issue.objects.filter(repository__project=project).count()
        data["number_of_pull_requests"] = PullRequest.objects.filter(repository__project=project).count()
        return Response(data)

    def update(self, request, *args, **kwargs):
        response = super().update(request, *args, **kwargs)
        return Response({"message": "Minimum confidence score successfully updated !", "data": response.data})

    def perform_create(self, serializer):
        project = serializer.save(active_step=0)
        ProjectRole.objects.create(
            user=self.request.user, project=project, project_role=ProjectRole.Role.PROJECT_MANAGER
        )

    @action(detail=True, methods=["POST"], url_path="fetch")
    def fetch(self, request, pk=None):
        fetch_repository_data.delay(project_id=pk, requested_by=request.user.pk)
        return Response(status=status.HTTP_202_ACCEPTED)

    @action(detail=True, methods=["GET"], url_path="users")
    def get_users(self, request, pk=None):
        project = get_object_or_404(self.get_queryset(), id=pk)
        users = ProjectRole.objects.filter(project=project)

        return Response(data=ProjectRoleSerializer(users, many=True).data, status=status.HTTP_200_OK)

    @get_users.mapping.post
    def add_user(self, request, pk=None):
        project = get_object_or_404(self.get_queryset(), id=pk)
        user = get_object_or_404(User.objects.all(), email=request.data["email"])
        try:
            ProjectRole.objects.create(user=user, project=project)
            return Response(data={"message": "User successfully added to the project."}, status=status.HTTP_201_CREATED)
        except IntegrityError:
            return Response(
                data={"message": "There is already such a user in this project."},
                status=status.HTTP_400_BAD_REQUEST,
            )

    @action(detail=True, methods=["DELETE"], url_path="users/(?P<user_id>[0-9]+)")
    def remove_user(self, request, pk=None, user_id=None):
        ProjectRole.objects.filter(user_id=user_id, project_id=pk).delete()
        return Response(
            data={"message": "User successfully deleted from the project"}, status=status.HTTP_204_NO_CONTENT
        )

    @action(detail=True, methods=["POST"], url_path="users/(?P<user_id>[0-9]+)/change-role")
    def change_role(self, request, pk=None, user_id=None):
        if request.user.id == int(user_id):
            return Response(
                data={"message": "You cannot change your own role."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        instance = ProjectRole.objects.filter(user_id=user_id, project_id=pk).first()
        instance.project_role = "D" if instance.project_role == "PM" else "PM"
        instance.save()
        return Response(data={"message": "User's role successfully changed"}, status=status.HTTP_200_OK)


class ProjectAnalysisAPIView(APIView):
    def get(self, request, *args, **kwargs):
        project = get_object_or_404(Project, id=kwargs.get("projectId"))
        pull_requests = PullRequest.objects.filter(repository__project=project)
        links = PullRequestIssueLink.objects.filter(
            pull_request__repository__project=project,
            issue__repository__project=project,
        )

        start_date = request.query_params.get("start_date", pull_requests.last().created_at.strftime("%Y-%m-%d"))
        end_date = request.query_params.get("end_date", datetime.now().strftime("%Y-%m-%d"))
        granularity = request.query_params.get("granularity", "overall").lower()

        start_date = datetime.strptime(start_date, "%Y-%m-%d")
        end_date = datetime.strptime(end_date, "%Y-%m-%d")
        if granularity == "weekly":
            delta = relativedelta(weeks=1)
        elif granularity == "monthly":
            delta = relativedelta(months=1)
        elif granularity == "yearly":
            delta = relativedelta(years=1)
        else:
            delta = relativedelta(years=1)

        date_range = []
        current_date = start_date
        while current_date < end_date:
            date_range.append(current_date)
            current_date += delta
        date_range.append(end_date)

        pull_request_counts = []
        linked_pull_request_counts = []
        for date in date_range:
            total_pull_request_count = pull_requests.filter(created_at__lte=date + timedelta(days=1)).count()
            analysis = links.filter(link_date__lte=date + timedelta(days=1)).aggregate(
                linked_pull_requests_count=Count("pull_request", distinct=True),
            )
            pull_request_counts.append(total_pull_request_count)
            linked_pull_request_counts.append(analysis["linked_pull_requests_count"])

        periodic_analysis = links.aggregate(
            user_suggested_links_count=Count(Case(When(suggested_by_user=True, is_relinked=True, then=1))),
            relink_suggested_links_count=Count(Case(When(suggested_by_user=False, is_relinked=True, then=1))),
            relinked_links_count=Count("pull_request", filter=Q(is_relinked=True), distinct=True),
            already_linked_count=Count("pull_request", filter=Q(is_relinked=False), distinct=True),
        )
        data = {
            "start_date": start_date,
            "end_date": end_date,
            "pull_request_statistics": get_line_chart_data(
                dates=[date.strftime("%Y-%m-%d") for date in date_range],
                labels=["Total PRs", "Linked PRs"],
                datasets=[pull_request_counts, linked_pull_request_counts],
            ),
            "link_statistics": get_pie_chart_data(
                labels=["Already Linked PRs", "Relinked PRs"],
                datasets=[periodic_analysis["already_linked_count"], periodic_analysis["relinked_links_count"]],
            ),
            "suggestion_statistics": get_pie_chart_data(
                labels=["Links Suggested by User", "Links Suggested by Relink"],
                datasets=[
                    periodic_analysis["user_suggested_links_count"],
                    periodic_analysis["relink_suggested_links_count"],
                ],
            ),
            **get_ml_statistics(pull_requests),
        }
        return Response(data)
