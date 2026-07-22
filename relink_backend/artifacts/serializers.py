from rest_framework import serializers

from relink_backend.artifacts.models import (
    Commit,
    Issue,
    PossiblePRIssueLink,
    PullRequest,
)


class BasicPullRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = PullRequest
        fields = "__all__"


class BasicIssueSerializer(serializers.ModelSerializer):
    class Meta:
        model = Issue
        fields = "__all__"


class IssueSerializer(serializers.Serializer):
    key = serializers.CharField(source="issue__key")
    summary = serializers.CharField(source="issue__summary")


class CommitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Commit
        fields = "__all__"


class PullRequestIssueLinkCreateSerializer(serializers.Serializer):
    pull_request = serializers.IntegerField()
    issues = serializers.ListField(child=serializers.IntegerField())
    ranks = serializers.ListField(child=serializers.IntegerField())

    def validate(self, data):
        if len(data["issues"]) != len(data["ranks"]):
            raise serializers.ValidationError("Issues and ranks don't match!")
        return data


class AdvancedIssueSerializer(serializers.ModelSerializer):
    class Meta:
        model = Issue
        fields = "__all__"


class PossiblePRIssueLinkSerializer(serializers.ModelSerializer):
    issue = AdvancedIssueSerializer()

    class Meta:
        model = PossiblePRIssueLink
        fields = ("id", "issue", "confidence_level")


class PossiblePRIssueLinkCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PossiblePRIssueLink
        fields = ("pull_request", "issue")
