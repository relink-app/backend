from rest_framework import serializers

from relink_backend.projects.models import Project, ProjectRole
from relink_backend.users.serializers import UserSerializer


class ProjectSerializer(serializers.ModelSerializer):
    user_role = serializers.CharField(read_only=True)

    class Meta:
        model = Project
        fields = (
            "id",
            "name",
            "description",
            "created_at",
            "user_role",
            "active_step",
        )


class ProjectRoleSerializer(serializers.ModelSerializer):
    user = UserSerializer()

    class Meta:
        model = ProjectRole
        fields = ["user", "project_role"]
