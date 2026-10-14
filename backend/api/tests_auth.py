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


    def test_change_password(self):
        self.client.login(
            username="vkovacic",
            password="test-password",
        )

        response = self.client.post(
            "/api/auth/change-password/",
            {
                "current_password": "test-password",
                "new_password": "New-Strong-Password-938!",
                "confirm_password": "New-Strong-Password-938!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()
        self.assertTrue(
            self.user.check_password("New-Strong-Password-938!")
        )

        # The current session should remain authenticated.
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # The new password should work for login.
        self.client.logout()
        self.assertTrue(
            self.client.login(
                username="vkovacic",
                password="New-Strong-Password-938!",
            )
        )

    def test_change_password_with_incorrect_current_password(self):
        self.client.login(
            username="vkovacic",
            password="test-password",
        )

        response = self.client.post(
            "/api/auth/change-password/",
            {
                "current_password": "wrong-password",
                "new_password": "New-Strong-Password-938!",
                "confirm_password": "New-Strong-Password-938!",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("test-password"))

    def test_change_password_with_mismatched_confirmation(self):
        self.client.login(
            username="vkovacic",
            password="test-password",
        )

        response = self.client.post(
            "/api/auth/change-password/",
            {
                "current_password": "test-password",
                "new_password": "New-Strong-Password-938!",
                "confirm_password": "Different-Password-938!",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("test-password"))


    def test_change_password_with_weak_password(self):
        self.client.login(
            username="vkovacic",
            password="test-password",
        )

        response = self.client.post(
            "/api/auth/change-password/",
            {
                "current_password": "test-password",
                "new_password": "123",
                "confirm_password": "123",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("test-password"))

    def test_anonymous_cannot_change_password(self):
        response = self.client.post(
            "/api/auth/change-password/",
            {
                "current_password": "test-password",
                "new_password": "New-Strong-Password-938!",
                "confirm_password": "New-Strong-Password-938!",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )