from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth.models import Group

from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from data.models import Film, Rating

from data.models import (
    Film,
    Proposition,
    Proposer,
    Rating,
)

User = get_user_model()


class RatingTests(APITestCase):

    def setUp(self):
        """Prepare proposer accounts, rating permissions and a film."""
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


        self.film = Film.objects.create(
            ordinal_number=1,
            name_croatian="Inception",
            name_original="Inception",
            director="Christopher Nolan",
            short_film=False,
            title_spoken=True,
            release_year=2010,
            length_minutes=148,
            rating_imdb="8.8",
            rating_letterboxd="4.2",
        )

        Proposition.objects.create(
            proposer=self.other_proposer,
            film=self.film,
            theme=None,
            date_watched="2026-10-07",
        )

        self.url = "/api/ratings/"
        self.update_url = f"/api/ratings/{self.film.id}/"
        self.my_ratings_url = "/api/ratings/me/"
        self.film_ratings_url = f"/api/films/{self.film.id}/ratings/"

    def test_anonymous_user_cannot_rate(self):
        """Reject ratings submitted without an authenticated user."""
        response = self.client.post(
            self.url,
            {
                "film": self.film.id,
                "rating": "4.5",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertEqual(
            Rating.objects.count(),
            0,
        )

    def test_authenticated_user_can_create_rating(self):
        """Allow an authorized proposer to create a film rating."""
        self.client.force_authenticate(
            user=self.user,
        )

        response = self.client.post(
            self.url,
            {
                "film": self.film.id,
                "rating": "4.5",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        rating = Rating.objects.get()

        self.assertEqual(
            rating.rater,
            self.user_proposer,
        )

        self.assertEqual(
            rating.film,
            self.film,
        )

        self.assertEqual(
            rating.rating,
            Decimal("4.5"),
        )

    def test_film_response_separates_global_and_personal_ratings(self):
        Rating.objects.create(
            rater=self.user_proposer,
            film=self.film,
            rating=Decimal("3.0"),
        )
        Rating.objects.create(
            rater=self.other_proposer,
            film=self.film,
            rating=Decimal("5.0"),
        )
        self.client.force_authenticate(user=self.user)

        response = self.client.get("/api/films/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        film_data = next(
            item for item in response.data if item["id"] == self.film.id
        )
        self.assertEqual(
            Decimal(str(film_data["cinerating"])),
            Decimal("4.0"),
        )
        self.assertEqual(
            Decimal(str(film_data["my_rating"])),
            Decimal("3.0"),
        )

    def test_rater_is_taken_from_authenticated_user(self):
        """Attribute a submitted rating to the authenticated proposer."""
        self.client.force_authenticate(
            user=self.user,
        )

        response = self.client.post(
            self.url,
            {
                "film": self.film.id,
                "rating": "4.5",
                "rater": self.other_proposer.id,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        rating = Rating.objects.get()

        self.assertEqual(
            rating.rater,
            self.user_proposer,
        )

    def test_user_can_rate_own_proposed_film(self):
        """Allow a proposer to rate a film they proposed."""
        self.client.force_authenticate(
            user=self.user,
        )

        self.film.proposition.proposer = self.user_proposer
        self.film.proposition.save()

        response = self.client.post(
            self.url,
            {
                "film": self.film.id,
                "rating": "5.0",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        rating = Rating.objects.get()

        self.assertEqual(
            rating.rater,
            self.user_proposer,
        )

    def test_user_can_update_their_existing_rating(self):
        """Allow a proposer to update their own rating."""
        self.client.force_authenticate(
            user=self.user,
        )

        Rating.objects.create(
            rater=self.user_proposer,
            film=self.film,
            rating="3.5",
        )

        response = self.client.patch(
            self.update_url,
            {
                "rating": "4.5",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            Rating.objects.count(),
            1,
        )

        rating = Rating.objects.get(
            rater=self.user_proposer,
            film=self.film,
        )

        self.assertEqual(
            rating.rating,
            Decimal("4.5"),
        )

    def test_user_cannot_update_another_users_rating(self):
        """Prevent a user from updating another proposer's rating."""
        self.client.force_authenticate(
            user=self.user,
        )

        Rating.objects.create(
            rater=self.other_proposer,
            film=self.film,
            rating="3.0",
        )

        response = self.client.patch(
            self.update_url,
            {
                "rating": "5.0",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        rating = Rating.objects.get(
            rater=self.other_proposer,
            film=self.film,
        )

        self.assertEqual(
            rating.rating,
            Decimal("3.0"),
        )

    def test_rating_below_minimum_is_rejected(self):
        """Reject ratings below the permitted minimum."""
        self.client.force_authenticate(
            user=self.user,
        )

        response = self.client.post(
            self.url,
            {
                "film": self.film.id,
                "rating": "0.4",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            Rating.objects.count(),
            0,
        )

    def test_rating_above_maximum_is_rejected(self):
        """Reject ratings above the permitted maximum."""
        self.client.force_authenticate(
            user=self.user,
        )

        response = self.client.post(
            self.url,
            {
                "film": self.film.id,
                "rating": "5.1",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            Rating.objects.count(),
            0,
        )

    def test_rating_can_use_any_one_decimal_value_in_range(self):
        """Accept in-range ratings with one decimal place."""
        self.client.force_authenticate(
            user=self.user,
        )

        response = self.client.post(
            self.url,
            {
                "film": self.film.id,
                "rating": "3.7",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        rating = Rating.objects.get(
            rater=self.user_proposer,
            film=self.film,
        )

        self.assertEqual(
            rating.rating,
            Decimal("3.7"),
        )

    def test_user_can_see_only_their_own_ratings(self):
        """Restrict the personal ratings list to the current proposer."""
        self.client.force_authenticate(
            user=self.user,
        )

        Rating.objects.create(
            rater=self.user_proposer,
            film=self.film,
            rating="4.5",
        )

        Rating.objects.create(
            rater=self.other_proposer,
            film=self.film,
            rating="3.0",
        )

        response = self.client.get(
            self.my_ratings_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(response.data),
            1,
        )

        self.assertEqual(
            response.data[0]["film"],
            self.film.id,
        )

        self.assertEqual(
            response.data[0]["name_croatian"],
            "Inception",
        )

        self.assertEqual(
            Decimal(response.data[0]["rating"]),
            Decimal("4.5"),
        )

    def test_user_can_see_named_ratings_from_other_users(self):
        self.client.force_authenticate(user=self.user)
        Rating.objects.create(
            rater=self.user_proposer,
            film=self.film,
            rating="4.5",
        )
        Rating.objects.create(
            rater=self.other_proposer,
            film=self.film,
            rating="3.0",
        )

        response = self.client.get(self.film_ratings_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["rater_name"], "Ana Anic")
        self.assertEqual(
            Decimal(str(response.data[0]["rating"])),
            Decimal("3.0"),
        )