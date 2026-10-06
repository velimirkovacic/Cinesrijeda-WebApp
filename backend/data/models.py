from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q


class Proposer(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="proposer",
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    date_of_birth = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Film(models.Model):
    ordinal_number = models.PositiveIntegerField(unique=True)
    name_croatian = models.CharField(max_length=255)
    name_original = models.CharField(max_length=255)
    director = models.CharField(max_length=255)
    short_film = models.BooleanField()
    title_spoken = models.BooleanField(null=True, blank=True)
    release_year = models.PositiveSmallIntegerField()
    length_minutes = models.PositiveIntegerField()

    rating_imdb = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(10),
        ],
    )
    rating_letterboxd = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0.5),
            MaxValueValidator(5),
        ],
    )

    class Meta:
        ordering = ["ordinal_number"]
        constraints = [
            models.CheckConstraint(
                condition=Q(rating_imdb__isnull=True)
                | (Q(rating_imdb__gte=1) & Q(rating_imdb__lte=10)),
                name="film_imdb_rating_1_10",
            ),
            models.CheckConstraint(
                condition=Q(rating_letterboxd__isnull=True)
                | (
                    Q(rating_letterboxd__gte=0.5)
                    & Q(rating_letterboxd__lte=5)
                ),
                name="film_letterboxd_rating_0_5",
            ),
        ]

    def __str__(self):
        return f"{self.ordinal_number}. {self.name_croatian}"


class Country(models.Model):
    name = models.CharField(max_length=150)

    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(valid_to__isnull=True)
                | Q(valid_from__isnull=True)
                | Q(valid_to__gte=F("valid_from")),
                name="country_valid_date_range",
            ),
        ]

    def __str__(self):
        return self.name


class FilmCountry(models.Model):
    film = models.ForeignKey(
        Film,
        on_delete=models.PROTECT,
        related_name="film_countries",
    )
    country = models.ForeignKey(
        Country,
        on_delete=models.PROTECT,
        related_name="film_countries",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["film", "country"],
                name="unique_film_country",
            ),
        ]

    def __str__(self):
        return f"{self.film} — {self.country}"


class Theme(models.Model):
    name = models.CharField(max_length=255)
    year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField()
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-year", "-month"]

        constraints = [
            models.CheckConstraint(
                condition=Q(month__gte=1) & Q(month__lte=12),
                name="theme_month_1_12",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.year}-{self.month:02d})"


class Proposition(models.Model):
    proposer = models.ForeignKey(
        Proposer,
        on_delete=models.PROTECT,
        related_name="propositions",
    )
    film = models.OneToOneField(
        Film,
        on_delete=models.PROTECT,
        related_name="proposition",
    )
    theme = models.ForeignKey(
        Theme,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="propositions",
    )
    date_watched = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_watched", "-created_at"]

    def __str__(self):
        return f"{self.film} — {self.date_watched}"


class Rating(models.Model):
    rater = models.ForeignKey(
        Proposer,
        on_delete=models.PROTECT,
        related_name="ratings",
    )
    film = models.ForeignKey(
        Film,
        on_delete=models.PROTECT,
        related_name="ratings",
    )
    rating = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(5),
        ],
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["rater", "film"],
                name="unique_rating_per_rater_film",
            ),
            models.CheckConstraint(
                condition=Q(rating__gte=0) & Q(rating__lte=5),
                name="rating_0_5",
            ),
        ]

    def __str__(self):
        return f"{self.rater} — {self.film}: {self.rating}"


class Law(models.Model):
    name = models.CharField(max_length=255)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Lawsuit(models.Model):
    class Judgement(models.TextChoices):
        GUILTY = "GUILTY", "Guilty"
        INNOCENT = "INNOCENT", "Innocent"

    class SentenceStatus(models.TextChoices):
        YES = "YES", "Yes"
        SERVING = "SERVING", "Serving"
        VIOLATED = "VIOLATED", "Violated"

    defendant = models.ForeignKey(
        Proposer,
        on_delete=models.PROTECT,
        related_name="lawsuits",
    )
    broken_law = models.ForeignKey(
        Law,
        on_delete=models.PROTECT,
        related_name="lawsuits",
    )
    judgement = models.CharField(
        max_length=10,
        choices=Judgement.choices,
    )
    sentence = models.TextField()
    sentence_status = models.CharField(
        max_length=10,
        choices=SentenceStatus.choices,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.defendant} — {self.broken_law}"