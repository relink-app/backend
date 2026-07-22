from rest_framework import serializers

from relink_backend.repositories.models import Repository


class RepositorySerializer(serializers.ModelSerializer):
    access_token = serializers.CharField(write_only=True, allow_blank=True)

    class Meta:
        model = Repository
        fields = ["id", "title", "url", "platform", "access_email", "access_token"]
