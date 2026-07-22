import os
from random import randint
from unittest.mock import patch

from cryptography.fernet import Fernet
from django.urls import reverse
from rest_framework.status import (
    HTTP_200_OK,
    HTTP_201_CREATED,
    HTTP_204_NO_CONTENT,
    HTTP_400_BAD_REQUEST,
    HTTP_404_NOT_FOUND,
)
from rest_framework.test import APITestCase

from relink_backend.artifacts.models import (
    PullRequest,
    PossiblePRIssueLink,
    PullRequestIssueLink
)
from relink_backend.artifacts.tests.factories import (
    IssueFactory,
    PossiblePRIssueLinkFactory,
    PullRequestFactory,
    PullRequestIssueLinkFactory,
)
from relink_backend.projects.models import ProjectRole
from relink_backend.projects.tests.factories import ProjectFactory
from relink_backend.repositories.tests.factories import RepositoryFactory
from relink_backend.users.tests.factories import UserFactory


class ArtifactsTestCase(APITestCase):
    def setUp(self):
        self.encryption_key = Fernet.generate_key().decode()
        os.environ["SECRET_CREDENTIAL_ENCRYPTION_KEY"] = self.encryption_key
        self.user = UserFactory()
        self.project = ProjectFactory()
        self.issue_repository = RepositoryFactory(platform="jira", project=self.project)
        self.pull_request_repository = RepositoryFactory(platform="azure", project=self.project)
        self.pull_request_one = PullRequestFactory(repository=self.pull_request_repository)
        self.pull_request_two = PullRequestFactory(repository=self.pull_request_repository)
        self.issue_one = IssueFactory(repository=self.issue_repository)
        self.project_role = ProjectRole.objects.create(
            user=self.user, project=self.project, project_role=ProjectRole.Role.PROJECT_MANAGER
        )
        self.client.force_login(user=self.user)
        self.possible_pr_issue_link_list_url = reverse(
            "artifacts:possible-links-list-create",
            kwargs={"projectId": self.project.id, "repositoryId": self.pull_request_repository.id},
        )
        self.possible_pr_issue_link_delete_link = reverse(
            "artifacts:possible-links-delete",
            kwargs={
                "projectId": self.project.id,
                "repositoryId": self.pull_request_repository.id,
                "pullRequestId": self.pull_request_one.id,
            },
        )
        self.pull_request_issue_link_create_url = reverse(
            "artifacts:links-create",
            kwargs={"projectId": self.project.id, "repositoryId": self.pull_request_repository.id},
        )

    def _generate_dataset(self, dataset_size):
        project = ProjectFactory()
        pull_request_repository = RepositoryFactory(
            project=project,
            platform="github"
        )
        issue_repository = RepositoryFactory(
            project=project,
            platform="jira"
        )
        for _ in range(dataset_size):
            pull_request = PullRequestFactory(repository=pull_request_repository)
            for i in range(5):
                issue = IssueFactory(repository=issue_repository)
                PossiblePRIssueLinkFactory(
                    pull_request=pull_request,
                    issue=issue,
                    confidence_level=randint(1, 100)
                )
        return project, pull_request_repository, issue_repository

    def test_pull_request_issue_link_create_with_one_issue(self):
        with patch("relink_backend.artifacts.views.link_pr_with_issues"):
            pull_request = PullRequestFactory(repository=self.pull_request_repository)
            possible_pr_issue_links = PossiblePRIssueLinkFactory.create_batch(3, pull_request=pull_request)
            issue = possible_pr_issue_links[0].issue
            data = {
                "pull_request": pull_request.id,
                "issues": [issue.id],
                "ranks": [1],
            }
            response = self.client.post(path=self.pull_request_issue_link_create_url, data=data)

            self.assertEqual(response.status_code, HTTP_201_CREATED)
            link = PullRequestIssueLink.objects.filter(pull_request_id=pull_request.id, issue_id=issue.id)
            self.assertTrue(link.exists())
            self.assertEqual(link.first().suggested_by_user, possible_pr_issue_links[0].suggested_by_user)
            self.assertEqual(PossiblePRIssueLink.objects.filter(pull_request_id=pull_request.id).count(), 0)
            self.assertEqual(PossiblePRIssueLink.all_objects.filter(pull_request_id=pull_request.id).count(), 3)

    def test_pull_request_issue_link_create_with_multiple_issues(self):
        with patch("relink_backend.artifacts.views.link_pr_with_issues"):
            pull_request = PullRequestFactory(repository=self.pull_request_repository)
            possible_pr_issue_links = PossiblePRIssueLinkFactory.create_batch(3, pull_request=pull_request)

            data = {
                "pull_request": pull_request.id,
                "issues": [possible_pr_issue_links[0].issue.id, possible_pr_issue_links[2].issue.id],
                "ranks": [1, 3],
            }
            response = self.client.post(path=self.pull_request_issue_link_create_url, data=data)
            self.assertEqual(response.status_code, HTTP_201_CREATED)
            links = PullRequestIssueLink.objects.filter(pull_request_id=pull_request.id)
            sorted_possible_pr_issue_links = sorted(possible_pr_issue_links, key=lambda x: x.created_at, reverse=True)
            self.assertEqual(links.count(), 2)
            self.assertEqual(links.first().suggested_by_user, sorted_possible_pr_issue_links[0].suggested_by_user)
            self.assertEqual(links.last().suggested_by_user, sorted_possible_pr_issue_links[2].suggested_by_user)
            self.assertEqual(PossiblePRIssueLink.objects.filter(pull_request_id=pull_request.id).count(), 0)
            self.assertEqual(PossiblePRIssueLink.all_objects.filter(pull_request_id=pull_request.id).count(), 3)

    def test_pull_request_issue_link_create_fail(self):
        with patch("relink_backend.artifacts.views.link_pr_with_issues"):
            # Try to link an already linked pull request
            pr_issue_link = PullRequestIssueLinkFactory(pull_request=self.pull_request_one)
            data = {"pull_request": self.pull_request_one.id, "issues": [pr_issue_link.issue.id], "ranks": [1]}
            response = self.client.post(path=self.pull_request_issue_link_create_url, data=data)
            self.assertEqual(response.status_code, HTTP_400_BAD_REQUEST)
            self.assertEqual(
                response.data["message"], "The link you attempted to establish already exists. Please refresh the page."
            )

            # Try to link an already ignored pull request
            data = {"pull_request": self.pull_request_two.id, "issues": [pr_issue_link.issue.id], "ranks": [1]}
            response = self.client.post(path=self.pull_request_issue_link_create_url, data=data)
            self.assertEqual(response.status_code, HTTP_400_BAD_REQUEST)
            self.assertEqual(
                response.data["message"],
                "The link you attempted to establish has been ignored by some other user. Please refresh the page.",
            )

    def test_pull_request_issue_link_create_view_link_pr_with_issues_method(self):
        possible_pr_issue_links = PossiblePRIssueLinkFactory.create_batch(3, pull_request=self.pull_request_one)
        data = {
            "pull_request": self.pull_request_one.id,
            "issues": [possible_pr_issue_links[0].issue.id],
            "ranks": [1],
        }
        response = self.client.post(path=self.pull_request_issue_link_create_url, data=data)
        self.assertEqual(response.status_code, HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["message"], "The PR could not be accessed.")

    def test_possible_pr_issue_link_list(self):
        for _ in range(5):
            issue_one = IssueFactory(repository=self.issue_repository)
            PossiblePRIssueLinkFactory(
                pull_request=self.pull_request_one, issue=issue_one, confidence_level=randint(30, 50)
            )
            issue_two = IssueFactory(repository=self.issue_repository)
            PossiblePRIssueLinkFactory(
                pull_request=self.pull_request_two, issue=issue_two, confidence_level=randint(70, 100)
            )

        response = self.client.get(self.possible_pr_issue_link_list_url)

        self.assertEqual(response.status_code, HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        self.assertEqual(len(response.data["results"][0]["possible_links"]), 5)
        self.assertEqual(response.data["results"][0]["id"], self.pull_request_two.id)

    def test_possible_pr_issue_link_order_by_title(self):
        project, pr_repository, issue_repository = self._generate_dataset(100)
        order_parameter = "title"
        pull_requests = PullRequest.objects.filter(
            repository=pr_repository
        ).order_by("title")
        pull_request_count = pull_requests.count()
        pull_request_titles = pull_requests.values_list(order_parameter, flat=True)

        expected_response = list(pull_request_titles)[:10]
        base_url = reverse(
            "artifacts:possible-links-list-create",
            kwargs={"projectId": project.id, "repositoryId": pr_repository.id},
        )
        url = f"{base_url}?ordering={order_parameter}"
        response = self.client.get(url)
        data = response.json()
        response_titles = [pr[order_parameter] for pr in data["results"]]
        self.assertEqual(data["count"], pull_request_count)
        self.assertEqual(expected_response, response_titles)

    def test_possible_pr_issue_link_order_by_date(self):
        project, pr_repository, issue_repository = self._generate_dataset(100)
        order_parameters = ["created_at", "closed_at"]

        for order_parameter in order_parameters:
            pull_requests = PullRequest.objects.filter(
                repository=pr_repository
            ).order_by(order_parameter)

            expected_result = list(pull_requests.values_list(order_parameter, flat=True))[:10]
            expected_result = [dt.strftime('%Y-%m-%dT%H:%M:%SZ') for dt in expected_result]
            base_url = reverse(
                "artifacts:possible-links-list-create",
                kwargs={"projectId": project.id, "repositoryId": pr_repository.id},
            )
            url = f"{base_url}?ordering={order_parameter}"
            response = self.client.get(url)
            data = response.json()
            results = [pr[order_parameter] for pr in data["results"]]
            self.assertEqual(expected_result, results)

    def test_possible_pr_issue_link_create(self):
        pull_request = PullRequestFactory(repository=self.pull_request_repository)
        issue = IssueFactory()
        data = {"pull_request": pull_request.id, "issue": issue.id}

        response = self.client.post(path=self.possible_pr_issue_link_list_url, data=data)

        self.assertEqual(response.status_code, HTTP_201_CREATED)
        possible_link = PossiblePRIssueLink.objects.filter(pull_request_id=pull_request.id, issue_id=issue.id)
        self.assertTrue(possible_link.exists())
        self.assertTrue(possible_link.first().confidence_level, 100)
        self.assertTrue(possible_link.first().suggested_by_user, True)

    def test_possible_pr_issue_link_delete(self):
        for _ in range(3):
            issue = IssueFactory(repository=self.issue_repository)
            PossiblePRIssueLinkFactory(pull_request=self.pull_request_one, issue=issue)

        self.assertEqual(PossiblePRIssueLink.objects.filter(pull_request_id=self.pull_request_one.id).count(), 3),

        response = self.client.delete(self.possible_pr_issue_link_delete_link)

        self.assertEqual(response.status_code, HTTP_204_NO_CONTENT)
        self.assertEqual(PossiblePRIssueLink.objects.filter(pull_request_id=self.pull_request_one.id).count(), 0)
        self.assertEqual(PossiblePRIssueLink.all_objects.filter(pull_request_id=self.pull_request_one.id).count(), 3)

    def test_repository_component_list(self):
        PullRequestFactory.create_batch(5)
        IssueFactory.create_batch(5)

        # Test for pull_requests
        url = reverse(
            "artifacts:repository-artifacts-list",
            kwargs={"projectId": self.project.id, "repositoryId": self.pull_request_repository.id},
        )
        response = self.client.get(url)
        sorted_response = sorted(response.data, key=lambda x: x["id"])

        self.assertEqual(response.status_code, HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        self.assertEqual(sorted_response[0]["id"], min(self.pull_request_one.id, self.pull_request_two.id))

        # Test for issues
        url = reverse(
            "artifacts:repository-artifacts-list",
            kwargs={"projectId": self.project.id, "repositoryId": self.issue_repository.id},
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], self.issue_one.id)

    def test_repository_component_list_not_found(self):
        repository = RepositoryFactory()
        url = reverse(
            "artifacts:repository-artifacts-list",
            kwargs={"projectId": self.project.id, "repositoryId": repository.id},
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, HTTP_404_NOT_FOUND)
