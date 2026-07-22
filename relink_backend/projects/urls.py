from django.urls import path
from rest_framework.routers import DefaultRouter

from relink_backend.projects import views

router = DefaultRouter()
router.register(r"projects", views.ProjectViewSet, basename="projects")


app_name = "projects"
urlpatterns = [
    path(
        "projects/<int:projectId>/analysis/",
        views.ProjectAnalysisAPIView.as_view(),
        name="project-analysis",
    ),
]
urlpatterns += router.urls
