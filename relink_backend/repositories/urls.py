from django.urls import path
from rest_framework.routers import DefaultRouter

from relink_backend.repositories.views import (
    RepositoryListCreateAPIView,
    RepositoryRetrieveUpdateDestroyAPIView,
    RepositoryValidateViewSet,
)

router = DefaultRouter()
router.register(r"", RepositoryValidateViewSet, basename="validate-repository")

app_name = "repositories"
urlpatterns = [
    path(
        "projects/<int:projectId>/repositories/",
        RepositoryListCreateAPIView.as_view(),
        name="repositories-list",
    ),
    path(
        "projects/<int:projectId>/repositories/<int:repositoryId>/",
        RepositoryRetrieveUpdateDestroyAPIView.as_view(),
        name="repositories-detail",
    ),
]
urlpatterns += router.urls
