from django.test import TestCase
from django.urls import reverse
from rest_framework.status import (
    HTTP_200_OK,
    HTTP_201_CREATED,
    HTTP_204_NO_CONTENT,
    HTTP_400_BAD_REQUEST,
)
from rest_framework.test import APITestCase

from relink_backend.artifacts.models import PullRequest
from relink_backend.artifacts.tests.factories import (
    IssueFactory,
    PullRequestFactory,
    PullRequestIssueLinkFactory,
)
from relink_backend.projects.models import Project, ProjectRole
from relink_backend.projects.tests.factories import ProjectFactory
from relink_backend.projects.utils import get_ml_statistics
from relink_backend.repositories.tests.factories import RepositoryFactory
from relink_backend.users.tests.factories import UserFactory


class ProjectsTestCase(APITestCase):
    def setUp(self):
        self.user = UserFactory()
        self.project = ProjectFactory()
        self.project_role = ProjectRole.objects.create(
            user=self.user, project=self.project, project_role=ProjectRole.Role.PROJECT_MANAGER
        )
        self.client.force_login(user=self.user)
        self.list_create_url = reverse("projects:projects-list")
        self.retrieve_update_destroy_url = reverse("projects:projects-detail", kwargs={"pk": self.project.id})

    def test_project_list(self):
        response = self.client.get(self.list_create_url)
        self.assertEqual(response.status_code, HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_projects_retrieve(self):
        response = self.client.get(self.retrieve_update_destroy_url)
        self.assertEqual(response.status_code, HTTP_200_OK)
        self.assertEqual(response.data["name"], self.project.name)

    def test_project_create(self):
        data = {"name": "Test Project", "description": "Test Description"}
        response = self.client.post(self.list_create_url, data=data)
        self.assertEqual(response.status_code, HTTP_201_CREATED)

    def test_project_update(self):
        data = {"description": "Changed Description"}
        response = self.client.patch(self.retrieve_update_destroy_url, data=data)
        self.project.refresh_from_db()
        self.assertEqual(response.status_code, HTTP_200_OK)
        self.assertEqual(self.project.description, data["description"])

    def test_project_delete(self):
        response = self.client.delete(self.retrieve_update_destroy_url)
        self.assertEqual(response.status_code, HTTP_204_NO_CONTENT)
        self.assertEqual(Project.objects.count(), 0)

    def test_project_get_users(self):
        response = self.client.get(self.retrieve_update_destroy_url + "users/")
        _ = UserFactory()
        self.assertEqual(response.status_code, HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["user"]["id"], self.user.id)

    def test_project_add_user(self):
        user = UserFactory()
        data = {
            "email": user.email,
            "full_name": user.full_name,
        }
        response = self.client.post(self.retrieve_update_destroy_url + "users/", data=data)
        self.assertEqual(response.status_code, HTTP_201_CREATED)
        self.assertEqual(self.project.roles.count(), 2)

    def test_project_delete_user(self):
        response = self.client.delete(self.retrieve_update_destroy_url + f"users/{self.user.id}/")
        self.assertEqual(response.status_code, HTTP_204_NO_CONTENT)
        self.assertEqual(self.project.roles.count(), 0)

    def test_project_update_user_role(self):
        # Request user cannot change their own role
        response = self.client.post(self.retrieve_update_destroy_url + f"users/{self.user.id}/change-role/", data={})
        self.project_role.refresh_from_db()
        self.assertEqual(response.status_code, HTTP_400_BAD_REQUEST)
        self.assertEqual(self.project_role.project_role, ProjectRole.Role.PROJECT_MANAGER)

        developer = ProjectRole.objects.create(
            project=self.project, user=UserFactory(), project_role=ProjectRole.Role.DEVELOPER
        )
        response = self.client.post(
            self.retrieve_update_destroy_url + f"users/{developer.user.id}/change-role/", data={}
        )
        developer.refresh_from_db()
        self.assertEqual(response.status_code, HTTP_200_OK)
        self.assertEqual(developer.project_role, ProjectRole.Role.PROJECT_MANAGER)


class ProjectAnalysisTestCae(TestCase):
    def setUp(self):
        self.user = UserFactory()
        self.project = ProjectFactory()
        self.project_role = ProjectRole.objects.create(
            user=self.user, project=self.project, project_role=ProjectRole.Role.PROJECT_MANAGER
        )
        self.repository = RepositoryFactory(project=self.project)
        pull_request_1 = PullRequestFactory(title="pr-1", repository=self.repository)
        issue_1 = IssueFactory(repository=self.repository)
        pull_request_2 = PullRequestFactory(title="pr-2", repository=self.repository)
        issue_2 = IssueFactory(repository=self.repository)
        pull_request_3 = PullRequestFactory(title="pr-3", repository=self.repository)
        issue_3 = IssueFactory(repository=self.repository)
        pull_request_4 = PullRequestFactory(title="pr-4", repository=self.repository)
        issue_4 = IssueFactory(repository=self.repository)
        issue_5 = IssueFactory(repository=self.repository)

        # Only one issue suggested by user
        PullRequestIssueLinkFactory(
            pull_request=pull_request_1, issue=issue_1, rank=1, suggested_by_user=True, is_relinked=True
        )

        # One issue suggested by user and one by relink
        PullRequestIssueLinkFactory(
            pull_request=pull_request_2, issue=issue_2, rank=1, suggested_by_user=True, is_relinked=True
        )
        PullRequestIssueLinkFactory(
            pull_request=pull_request_2, issue=issue_1, rank=3, suggested_by_user=False, is_relinked=True
        )

        # One issue suggested by relink
        PullRequestIssueLinkFactory(
            pull_request=pull_request_3, issue=issue_3, rank=4, suggested_by_user=False, is_relinked=True
        )

        # Two issues suggested by relink
        PullRequestIssueLinkFactory(
            pull_request=pull_request_4, issue=issue_4, rank=1, suggested_by_user=False, is_relinked=True
        )
        PullRequestIssueLinkFactory(
            pull_request=pull_request_4, issue=issue_5, rank=5, suggested_by_user=False, is_relinked=True
        )

    def test_ml_statistics(self):
        pull_requests = PullRequest.objects.all()
        ml_statistics = get_ml_statistics(pull_requests)

        self.assertEqual(float(ml_statistics["mrr_score"]), 0.438)
        self.assertEqual(float(ml_statistics["top_n_scores"]["top_one"]), 0.25)
        self.assertEqual(float(ml_statistics["top_n_scores"]["top_three"]), 0.5)
        self.assertEqual(float(ml_statistics["top_n_scores"]["top_five"]), 0.75)
