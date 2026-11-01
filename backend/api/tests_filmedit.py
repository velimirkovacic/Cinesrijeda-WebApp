from datetime import date
from decimal import Decimal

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
    Rating,
    Theme,
)

User = get_user_model()

class FilmEditTests(APITestCase):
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

    def create_film(self):
        """Create and return a film through the API for update tests."""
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

        return Film.objects.get()



    def test_anonymous_user_cannot_edit_film(self):
        """Reject film edits without an authenticated user."""
        film = self.create_film()

        self.client.force_authenticate(user=None)

        response = self.client.patch(
            f"/api/films/{film.id}/",
            {
                "name_croatian": "Changed",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )


    def test_authenticated_user_can_edit_any_film(self):
        """Allow an authorized proposer to edit another proposer's film."""
        film = self.create_film()

        self.assertEqual(
            film.proposition.proposer,
            self.other_proposer,
        )

        response = self.client.patch(
            f"/api/films/{film.id}/",
            {
                "name_croatian": "Changed Film",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        film.refresh_from_db()

        self.assertEqual(
            film.name_croatian,
            "Changed Film",
        )


    def test_patch_updates_only_provided_fields(self):
        """Leave omitted film fields unchanged in a partial update."""
        film = self.create_film()

        original_director = film.director
        original_release_year = film.release_year

        response = self.client.patch(
            f"/api/films/{film.id}/",
            {
                "name_croatian": "Only This Changed",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        film.refresh_from_db()

        self.assertEqual(
            film.name_croatian,
            "Only This Changed",
        )
        self.assertEqual(
            film.director,
            original_director,
        )
        self.assertEqual(
            film.release_year,
            original_release_year,
        )


    def test_film_fields_can_be_updated(self):
        """Persist changes to editable film fields."""
        film = self.create_film()

        response = self.client.patch(
            f"/api/films/{film.id}/",
            {
                "name_croatian": "Novi hrvatski naziv",
                "name_original": "New Original Title",
                "director": "New Director",
                "short_film": True,
                "title_spoken": False,
                "release_year": 2025,
                "length_minutes": 95,
                "rating_imdb": "8.1",
                "rating_letterboxd": "4.0",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        film.refresh_from_db()

        self.assertEqual(
            film.name_croatian,
            "Novi hrvatski naziv",
        )
        self.assertEqual(
            film.name_original,
            "New Original Title",
        )
        self.assertEqual(
            film.director,
            "New Director",
        )
        self.assertTrue(film.short_film)
        self.assertFalse(film.title_spoken)
        self.assertEqual(film.release_year, 2025)
        self.assertEqual(film.length_minutes, 95)
        self.assertEqual(film.rating_imdb, Decimal("8.1"))
        self.assertEqual(film.rating_letterboxd, Decimal("4.0"))


    def test_proposition_fields_can_be_updated(self):
        """Persist changes to the film's proposer, theme and screening date."""
        film = self.create_film()

        other_theme = Theme.objects.create(
            name="Updated theme",
            year=2026,
            month=11,
            description="Updated description",
        )

        response = self.client.patch(
            f"/api/films/{film.id}/",
            {
                "proposer": self.user_proposer.id,
                "theme": other_theme.id,
                "date_watched": "2026-10-10",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        proposition = film.proposition
        proposition.refresh_from_db()

        self.assertEqual(
            proposition.proposer,
            self.user_proposer,
        )
        self.assertEqual(
            proposition.theme,
            other_theme,
        )
        self.assertEqual(
            proposition.date_watched,
            date(2026, 10, 10),
        )



    def test_countries_can_be_updated(self):
        """Replace the film's country associations on update."""
        film = self.create_film()

        response = self.client.patch(
            f"/api/films/{film.id}/",
            {
                "countries": [self.france.id],
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        country_ids = set(
            FilmCountry.objects
            .filter(film=film)
            .values_list("country_id", flat=True)
        )

        self.assertEqual(
            country_ids,
            {self.france.id},
        )


    def test_id_and_ordinal_number_cannot_be_changed(self):
        """Keep the film ID and server-assigned ordinal read-only."""
        film = self.create_film()

        original_id = film.id
        original_ordinal_number = film.ordinal_number

        response = self.client.patch(
            f"/api/films/{film.id}/",
            {
                "id": 999999,
                "ordinal_number": 999999,
                "name_croatian": "Changed Film",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        film.refresh_from_db()

        self.assertEqual(
            film.id,
            original_id,
        )
        self.assertEqual(
            film.ordinal_number,
            original_ordinal_number,
        )
        self.assertEqual(
            film.name_croatian,
            "Changed Film",
        )



    def test_editing_film_does_not_modify_user_ratings(self):
        """Preserve existing ratings when a film is edited."""
        film = self.create_film()

        rating = Rating.objects.create(
            rater=self.user_proposer,
            film=film,
            rating="4.5",
        )

        response = self.client.patch(
            f"/api/films/{film.id}/",
            {
                "name_croatian": "Edited Film",
                "rating_imdb": "8.5",
                "rating_letterboxd": "4.3",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        rating.refresh_from_db()

        self.assertEqual(
            rating.rating,
            Decimal("4.5"),
        )
        self.assertEqual(
            rating.rater,
            self.user_proposer,
        )
        self.assertEqual(
            rating.film,
            film,
        )


    def test_theme_can_be_changed_to_null(self):
        """Allow an existing proposition's theme to be cleared."""
        film = self.create_film()

        self.assertIsNotNone(
            film.proposition.theme,
        )

        response = self.client.patch(
            f"/api/films/{film.id}/",
            {
                "theme": None,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        proposition = film.proposition
        proposition.refresh_from_db()

        self.assertIsNone(
            proposition.theme,
        )

        self.assertIsNone(
            response.data["theme"],
        )