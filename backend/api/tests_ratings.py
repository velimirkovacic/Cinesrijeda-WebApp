from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from data.models import (
    Country,
    Film,
    Proposition,
    Proposer,
    Rating,
    Theme,
)

User = get_user_model()


class RatingTests(APITestCase):

    def setUp(self):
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
        self.my_ratings_url = "/api/my-ratings/"

    def test_anonymous_user_cannot_rate(self):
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

    def test_authenticated_user_can_rate(self):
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

    def test_rater_is_taken_from_authenticated_user(self):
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

    def test_rating_same_user_and_film_updates_existing_rating(self):
        self.client.force_authenticate(user=self.user)

        first_response = self.client.post(
            self.url,
            {
                "film": self.film.id,
                "rating": "3.5",
            },
            format="json",
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_201_CREATED,
        )

        second_response = self.client.post(
            self.url,
            {
                "film": self.film.id,
                "rating": "4.5",
            },
            format="json",
        )

        self.assertEqual(
            second_response.status_code,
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



    def test_rating_below_minimum_is_rejected(self):
        self.client.force_authenticate(user=self.user)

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
        self.client.force_authenticate(user=self.user)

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
        self.client.force_authenticate(user=self.user)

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