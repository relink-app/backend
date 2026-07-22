from rest_framework.decorators import action
from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
    get_object_or_404,
)
from rest_framework.viewsets import ViewSet

from relink_backend.projects.utils import get_user_projects
from relink_backend.repositories.serializers import RepositorySerializer
from relink_backend.repositories.utils import VALIDATE_REPOSITORY_MAPPING


class RepositoryListCreateAPIView(ListCreateAPIView):
    serializer_class = RepositorySerializer

    def get_queryset(self):
        project = get_object_or_404(get_user_projects(self.request.user), id=self.kwargs.get("projectId"))
        repositories = project.repositories.all()
        return repositories

    def perform_create(self, serializer):
        project = get_object_or_404(get_user_projects(self.request.user), id=self.kwargs.get("projectId"))
        serializer.save(project=project)


class RepositoryRetrieveUpdateDestroyAPIView(RetrieveUpdateDestroyAPIView):
    serializer_class = RepositorySerializer
    lookup_url_kwarg = "repositoryId"

    def get_queryset(self):
        project = get_object_or_404(get_user_projects(self.request.user), id=self.kwargs.get("projectId"))
        repositories = project.repositories.all()
        return repositories

    def perform_update(self, serializer):
        project = get_object_or_404(get_user_projects(self.request.user), id=self.kwargs.get("projectId"))
        serializer.save(project=project)


class RepositoryValidateViewSet(ViewSet):
    @action(detail=False, methods=["POST"], url_path="validate-repository")
    def validate_repository(self, request):
        return VALIDATE_REPOSITORY_MAPPING[request.data["platform"]](request.data)
