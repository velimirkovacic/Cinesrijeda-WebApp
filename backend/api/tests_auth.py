from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class AuthenticationTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="vkovacic",
            password="test-password",
        )

    def test_anonymous_cannot_access_me(self):
        response = self.client.get("/api/auth/me/")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_login(self):
        response = self.client.post(
            "/api/auth/login/",
            {
                "username": "vkovacic",
                "password": "test-password",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "vkovacic")

    def test_me_returns_authenticated_user(self):
        self.client.login(
            username="vkovacic",
            password="test-password",
        )

        response = self.client.get("/api/auth/me/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "vkovacic")

    def test_invalid_login(self):
        response = self.client.post(
            "/api/auth/login/",
            {
                "username": "vkovacic",
                "password": "wrong-password",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_logout(self):
        self.client.login(
            username="vkovacic",
            password="test-password",
        )

        response = self.client.post("/api/auth/logout/")

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        response = self.client.get("/api/auth/me/")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )