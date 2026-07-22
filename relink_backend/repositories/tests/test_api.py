import json
import os

from cryptography.fernet import Fernet
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from relink_backend.projects.models import ProjectRole
from relink_backend.projects.tests.factories import ProjectFactory
from relink_backend.repositories.models import Repository
from relink_backend.repositories.serializers import RepositorySerializer
from relink_backend.repositories.tests.factories import RepositoryFactory
from relink_backend.users.tests.factories import UserFactory


class TestRepositoryAPI(APITestCase):
    def setUp(self):
        self.encryption_key = Fernet.generate_key().decode()
        os.environ["SECRET_CREDENTIAL_ENCRYPTION_KEY"] = self.encryption_key
        self.superuser = UserFactory(is_superuser=True)
        self.project = ProjectFactory()
        self.project_role = ProjectRole.objects.create(
            user=self.superuser, project=self.project, project_role=ProjectRole.Role.PROJECT_MANAGER
        )
        self.repository1 = RepositoryFactory(project=self.project)
        self.repository2 = RepositoryFactory(project=self.project)
        self.client.force_login(user=self.superuser)
        self.list_create_url = reverse("repositories:repositories-list", kwargs={"projectId": self.project.id})
        self.retrieve_update_destroy_url = reverse(
            "repositories:repositories-detail",
            kwargs={"projectId": self.project.id, "repositoryId": self.repository1.id},
        )

        self.repository_data = {
            "title": "Test Repository",
            "url": "https://www.test.com",
            "platform": "github",
            "access_token": "",
        }

    def test_os_encryption_key(self):
        self.assertEqual(os.environ["SECRET_CREDENTIAL_ENCRYPTION_KEY"], self.encryption_key)

    def test_repository_list(self):
        response = self.client.get(self.list_create_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, self.repository1.url)
        self.assertEqual(2, len(response.json()))

    def test_repository_create(self):
        response = self.client.post(self.list_create_url, self.repository_data, format="json")
        created_object = json.loads(response.content)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNotNone(created_object["id"])
        self.assertEqual(3, Repository.objects.count())
        self.assertEqual(self.repository_data["url"], created_object["url"])

    def test_repository_retrieve(self):
        response = self.client.get(self.retrieve_update_destroy_url)
        repository = response.json()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(repository["url"], self.repository1.url)
        self.assertEqual(repository, RepositorySerializer(self.repository1).data)

    def test_repository_update(self):
        self.assertNotEqual(self.repository1.url, self.repository_data["url"])
        response = self.client.put(self.retrieve_update_destroy_url, self.repository_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        updated_repository = Repository.objects.get(id=self.repository1.id)
        self.assertEqual(updated_repository.url, self.repository_data["url"])

    def test_repository_destroy(self):
        response = self.client.delete(self.retrieve_update_destroy_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(1, Repository.objects.count())
        with self.assertRaises(Repository.DoesNotExist):
            Repository.objects.get(id=self.repository1.id)
