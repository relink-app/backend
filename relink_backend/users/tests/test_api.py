from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from relink_backend.users.models import User
from relink_backend.users.tests.factories import UserFactory


class TestUserAuthentication(APITestCase):
    def setUp(self):
        self.user_password = "test"
        self.user = UserFactory(password=self.user_password)
        self.user_register_url = reverse("users:user-register")
        self.user_login_url = reverse("users:user-login")
        self.user_logout_url = reverse("users:user-logout")
        self.user_change_password_url = reverse("users:user-change-password")
        self.user_me_url = reverse("users:user-me")

    def test_user_registration(self):
        data = {"email": "relink@gmail.com", "full_name": "relink admin", "password": "test"}
        response = self.client.post(self.user_register_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email=data["email"], full_name=data["full_name"])
        self.assertNotEqual(user.password, data["password"])

    def test_user_login(self):
        data = {"email": self.user.email, "password": self.user_password}
        print(self.user.password)
        response = self.client.post(self.user_login_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_user_logout(self):
        data = {"email": self.user.email, "password": self.user_password}
        response = self.client.post(self.user_login_url, data, format="json")
        response_token = response.data["token"]
        token = Token.objects.get(user__email=self.user.email).key
        self.assertEqual(token, response_token)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token)
        response = self.client.get(self.user_logout_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_user_change_password_success(self):
        data = {"current_password": self.user_password, "new_password": "new", "confirm_password": "new"}
        self.user.set_password(data["current_password"])
        self.client.force_authenticate(self.user)
        response = self.client.post(self.user_change_password_url, data, format="json")
        self.assertEqual(self.user.check_password(data["new_password"]), True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_user_change_password_fail(self):
        # Unmatching new passwords
        data = {"current_password": self.user_password, "new_password": "test", "confirm_password": "test2"}
        self.client.force_authenticate(self.user)
        response = self.client.post(self.user_change_password_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Wrong current password
        data = {"current_password": "wrong", "new_password": "test", "confirm_password": "test2"}
        response = self.client.post(self.user_change_password_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_user_me(self):
        self.client.force_authenticate(self.user)
        response = self.client.get(self.user_me_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data.get("full_name"), self.user.full_name)
        self.assertEqual(response.data.get("email"), self.user.email)
