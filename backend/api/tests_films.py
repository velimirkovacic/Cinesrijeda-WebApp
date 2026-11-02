from datetime import date

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth.models import Group

from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from data.models import Film, Rating

from data.models import (
    Country,
    Film,
    FilmCountry,
    Proposition,
    Proposer,
    Theme,
)


User = get_user_model()


class FilmCreateTests(APITestCase):

    def setUp(self):
        """Prepare proposer permissions, reference data and a valid film payload."""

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



        self.user = User.objects.create_user(
            username="marko",
            password="password123",
        )

        self.other_user = User.objects.create_user(
            username="ana",
            password="password123",
        )

        self.user_proposer = Proposer.objects.create(
            user=self.user,
            first_name="Marko",
            last_name="Markovic",
        )

        self.other_proposer = Proposer.objects.create(
            user=self.other_user,
            first_name="Ana",
            last_name="Anic",
        )

        self.user.groups.add(proposer_group)
        self.other_user.groups.add(proposer_group)


        self.croatia = Country.objects.create(
            name="Croatia",
        )

        self.france = Country.objects.create(
            name="France",
        )

        self.theme = Theme.objects.create(
            name="Example theme",
            year=2026,
            month=10,
            description="Example description",
        )

        self.url = "/api/films/"

        self.valid_payload = {
            "name_croatian": "Inception",
            "name_original": "Inception",
            "director": "Christopher Nolan",
            "short_film": False,
            "title_spoken": True,
            "release_year": 2010,
            "length_minutes": 148,
            "rating_imdb": "8.8",
            "rating_letterboxd": "4.2",
            "countries": [
                self.croatia.id,
                self.france.id,
            ],
            "proposer": self.other_proposer.id,
            "theme": self.theme.id,
            "date_watched": "2026-10-07",
        }

    def test_anonymous_user_cannot_create_film(self):
        """Reject film creation without an authenticated user."""
        response = self.client.post(
            self.url,
            self.valid_payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertEqual(Film.objects.count(), 0)
        self.assertEqual(Proposition.objects.count(), 0)

    def test_authenticated_user_can_create_film(self):
        """Create a film using an authorized proposer account."""
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            self.url,
            self.valid_payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(Film.objects.count(), 1)
        self.assertEqual(Proposition.objects.count(), 1)

    def test_authenticated_user_can_choose_another_proposer(self):
        """Allow the creator to attribute the film to another proposer."""
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            self.url,
            self.valid_payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        proposition = Proposition.objects.get()

        self.assertEqual(
            proposition.proposer,
            self.other_proposer,
        )

        self.assertNotEqual(
            proposition.proposer,
            self.user_proposer,
        )

    def test_proposer_is_returned_in_response(self):
        """Include the selected proposer in the created film response."""
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            self.url,
            self.valid_payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            response.data["proposer"],
            {
                "id": self.other_proposer.id,
                "first_name": self.other_proposer.first_name,
                "last_name": self.other_proposer.last_name,
            },
        )

    def test_ordinal_number_is_assigned_by_backend(self):
        """Assign film ordinal numbers on the server."""
        self.client.force_authenticate(user=self.user)

        Film.objects.create(
            ordinal_number=10,
            name_croatian="Existing film",
            name_original="Existing film",
            director="Director",
            short_film=False,
            title_spoken=True,
            release_year=2020,
            length_minutes=100,
        )

        response = self.client.post(
            self.url,
            self.valid_payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        film = Film.objects.get(
            name_croatian="Inception",
        )

        self.assertEqual(
            film.ordinal_number,
            11,
        )

    def test_theme_can_be_null(self):
        """Allow a film proposition without a theme."""
        self.client.force_authenticate(user=self.user)

        payload = self.valid_payload.copy()
        payload["theme"] = None

        response = self.client.post(
            self.url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        proposition = Proposition.objects.get()

        self.assertIsNone(proposition.theme)

        self.assertIsNone(response.data["theme"])

    def test_countries_are_created(self):
        """Create the film's country association records."""
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            self.url,
            self.valid_payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        film = Film.objects.get()

        country_ids = set(
            FilmCountry.objects
            .filter(film=film)
            .values_list("country_id", flat=True)
        )

        self.assertEqual(
            country_ids,
            {
                self.croatia.id,
                self.france.id,
            },
        )

    def test_proposer_is_required(self):
        """Reject a film payload that omits its proposer."""
        self.client.force_authenticate(user=self.user)

        payload = self.valid_payload.copy()
        del payload["proposer"]

        response = self.client.post(
            self.url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn(
            "proposer",
            response.data,
        )

        self.assertEqual(Film.objects.count(), 0)
        self.assertEqual(Proposition.objects.count(), 0)

    def test_invalid_proposer_is_rejected(self):
        """Reject a proposer ID that does not exist."""
        self.client.force_authenticate(user=self.user)

        payload = self.valid_payload.copy()
        payload["proposer"] = 999999

        response = self.client.post(
            self.url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn(
            "proposer",
            response.data,
        )

        self.assertEqual(Film.objects.count(), 0)
        self.assertEqual(Proposition.objects.count(), 0)