from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from rest_framework.test import APIClient
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from data.models import Film, Rating

User = get_user_model()


class AuthenticationTests(APITestCase):

    def setUp(self):
        """Create a proposer account and its film and rating permissions."""
        self.user = User.objects.create_user(
            username="vkovacic",
            password="test-password",
        )

        proposer_group, _ = Group.objects.get_or_create(name="Proposer")

        for model, actions in [
            (Film, ["add_film", "change_film"]),
            (Rating, ["add_rating", "change_rating"]),
        ]:
            content_type = ContentType.objects.get_for_model(model)
            perms = Permission.objects.filter(
                content_type=content_type,
                codename__in=actions,
            )
            proposer_group.permissions.add(*perms)

        self.user.groups.add(proposer_group)


    def test_anonymous_cannot_access_me(self):
        """Require authentication to inspect the current account."""
        response = self.client.get("/api/auth/me/")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_login(self):
        """Authenticate valid credentials and return the user."""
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
        """Return the user associated with the current session."""
        self.client.login(
            username="vkovacic",
            password="test-password",
        )

        response = self.client.get("/api/auth/me/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "vkovacic")

    def test_invalid_login(self):
        """Reject incorrect login credentials."""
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
        """End an authenticated session."""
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
        """Change a valid password while keeping the session authenticated."""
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
        """Reject a password change when the current password is wrong."""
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
        """Reject a password change when confirmation does not match."""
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
        """Reject a new password that fails configured validation."""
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
        """Require authentication to change a password."""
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



class GuestLoginTests(TestCase):
    def setUp(self):
        """Prepare a guest account and its Viewer group."""
        self.client = APIClient()
        self.guest_username = "guest"
        self.guest_group = Group.objects.create(name="Viewer")
        self.proposer_group = Group.objects.create(name="Proposer")

        User = get_user_model()
        self.guest = User.objects.create_user(
            username=self.guest_username,
            password=None,
        )
        self.guest.groups.add(self.guest_group)

    def test_guest_login_succeeds_without_password(self):
        """Allow the configured Viewer guest to start a session."""
        with self.settings(GUEST_USERNAME=self.guest_username):
            # The view reads os.environ, so set the environment explicitly.
            from unittest.mock import patch

            with patch.dict(os.environ, {"GUEST_USERNAME": self.guest_username}):
                response = self.client.post("/api/auth/guest/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["username"], self.guest_username)

        # Confirm the response established an authenticated session.
        me_response = self.client.get("/api/auth/me/")
        self.assertEqual(me_response.status_code, 200)
        self.assertEqual(me_response.data["username"], self.guest_username)

    def test_guest_login_fails_if_account_does_not_exist(self):
        """Reject guest login when the configured account is missing."""
        from unittest.mock import patch

        with patch.dict(os.environ, {"GUEST_USERNAME": "missing_guest"}):
            response = self.client.post("/api/auth/guest/")

        self.assertEqual(response.status_code, 503)

    def test_guest_login_fails_if_account_is_inactive(self):
        """Reject guest login when the account is inactive."""
        from unittest.mock import patch

        self.guest.is_active = False
        self.guest.save(update_fields=["is_active"])

        with patch.dict(os.environ, {"GUEST_USERNAME": self.guest_username}):
            response = self.client.post("/api/auth/guest/")

        self.assertEqual(response.status_code, 503)

    def test_guest_login_fails_if_account_is_not_in_viewer_group(self):
        """Reject guest login when the account lacks the Viewer group."""
        from unittest.mock import patch

        self.guest.groups.clear()

        with patch.dict(os.environ, {"GUEST_USERNAME": self.guest_username}):
            response = self.client.post("/api/auth/guest/")

        self.assertEqual(response.status_code, 503)

    def test_guest_login_fails_if_account_is_also_proposer(self):
        """Reject guest login when the guest also has the Proposer group."""
        from unittest.mock import patch

        self.guest.groups.add(self.proposer_group)

        with patch.dict(os.environ, {"GUEST_USERNAME": self.guest_username}):
            response = self.client.post("/api/auth/guest/")

        self.assertEqual(response.status_code, 503)