from decimal import Decimal
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q


class Proposer(models.Model):
    """A user profile that can propose films and, if enabled, theme choices."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="proposer",
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    can_vote = models.BooleanField(default=False)

    class Meta:
        ordering = ["last_name", "first_name"]

    def __str__(self):
        """Show the proposer's full name in admin and related displays."""
        return f"{self.first_name} {self.last_name}"


class Film(models.Model):
    """A catalogue film, identified by a unique sequential ordinal number."""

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
            MinValueValidator(Decimal("0.5")),
            MaxValueValidator(Decimal("5.0")),
        ],
    )

    poster = models.ImageField(upload_to="film_posters/", blank=True, null=True)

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
                | (Q(rating_letterboxd__gte=0.5) & Q(rating_letterboxd__lte=5)),
                name="film_letterboxd_rating_0_5",
            ),
        ]

    def __str__(self):
        """Identify the film by its ordinal number and Croatian title."""
        return f"{self.ordinal_number}. {self.name_croatian}"

class Country(models.Model):
    """A uniquely named country that can be associated with films."""

    name = models.CharField(max_length=150, unique=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name"],
                name="unique_country",
            ),
        ]



    def __str__(self):
        """Show the country name."""
        return self.name


class FilmCountry(models.Model):
    """Associate a film with a country once per film-country pair."""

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
        """Show both sides of the film-country association."""
        return f"{self.film} — {self.country}"


class Theme(models.Model):
    """The selected calendar theme, with at most one theme per month."""

    name = models.CharField(max_length=255)
    year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField()
    description = models.TextField()

    class Meta:
        ordering = ["-year", "-month"]

        constraints = [
            models.CheckConstraint(
                condition=Q(month__gte=1) & Q(month__lte=12),
                name="theme_month_1_12",
            ),
            models.UniqueConstraint(
                fields=["year", "month"],
                name="unique_theme_year_month",
            ),
        ]

    def __str__(self):
        """Show the theme name and its calendar month."""
        return f"{self.name} ({self.year}-{self.month:02d})"


class ThemeElection(models.Model):
    """A month's vote for the following month's calendar theme.

    Finalization takes precedence over voting_open. A finalized election with
    no winning_proposal represents the no-theme choice.
    """

    year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField()
    voting_open = models.BooleanField(default=False)
    finalized_at = models.DateTimeField(null=True, blank=True)
    winning_proposal = models.ForeignKey(
        "ThemeProposal", on_delete=models.PROTECT, null=True, blank=True,
        related_name="won_elections",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["year", "month"], name="unique_theme_election_month"),
            models.CheckConstraint(condition=Q(month__gte=1) & Q(month__lte=12), name="election_month_1_12"),
        ]

    def __str__(self):
        """Show the month in which the election is held."""
        return f"{self.year}-{self.month:02d}"


class ThemeProposal(models.Model):
    """One proposer's replaceable theme suggestion for an election."""

    election = models.ForeignKey(ThemeElection, on_delete=models.PROTECT, related_name="proposals")
    proposer = models.ForeignKey(Proposer, on_delete=models.PROTECT, related_name="theme_proposals")
    name = models.CharField(max_length=255)
    description = models.TextField()
    inspiration = models.TextField(blank=True)
    reference_films = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [
            models.UniqueConstraint(fields=["election", "proposer"], name="unique_theme_proposal_per_proposer"),
        ]

    def __str__(self):
        """Show the ID used in ballot rankings next to the proposal name."""
        return f"#{self.pk} {self.name}"


class ThemeBallot(models.Model):
    """A proposer's ordered choice IDs; 0 represents the no-theme option.

    submitted_at records the initial submission, not later ballot revisions.
    """

    election = models.ForeignKey(ThemeElection, on_delete=models.PROTECT, related_name="ballots")
    proposer = models.ForeignKey(Proposer, on_delete=models.PROTECT, related_name="theme_ballots")
    ranking = models.JSONField()
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["election", "proposer"], name="unique_theme_ballot_per_proposer"),
        ]

    def __str__(self):
        """Show the voter and the election month."""
        return f"{self.proposer} ({self.election})"


class Proposition(models.Model):
    """A film's proposer, optional theme and screening date."""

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

    class Meta:
        ordering = ["-date_watched"]

    def __str__(self):
        """Show the film and screening date."""
        return f"{self.film} — {self.date_watched}"


class Rating(models.Model):
    """A proposer's single rating for a film, constrained to 0.5 through 5."""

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
            MinValueValidator(Decimal("0.5")),
            MaxValueValidator(Decimal("5.0")),
        ],
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["rater", "film"],
                name="unique_rating_per_rater_film",
            ),
            models.CheckConstraint(
                condition=Q(rating__gte=0.5) & Q(rating__lte=5),
                name="rating_0_5",
            ),
        ]

    def __str__(self):
        """Show the rater, film and rating."""
        return f"{self.rater} — {self.film}: {self.rating}"


class Law(models.Model):
    """A named club law and its optional date."""

    name = models.CharField(max_length=255)
    text = models.TextField()
    law_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        """Show the law name."""
        return self.name


class Lawsuit(models.Model):
    """A proposer's alleged breach, judgement and sentence status."""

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
        related_name="lawsuit",
    )
    broken_law = models.ForeignKey(
        Law,
        on_delete=models.PROTECT,
        related_name="lawsuit",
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
    crime_date = models.DateField()

    class Meta:
        ordering = ["-crime_date"]

    def __str__(self):
        """Show the defendant and the law involved."""
        return f"{self.defendant} — {self.broken_law}"