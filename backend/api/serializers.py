from decimal import Decimal
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers
from django.db import transaction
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

class RelativeImageField(serializers.ImageField):
    """Validate poster uploads and expose their relative media URLs."""

    MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
    MAX_IMAGE_DIMENSION = 6000
    MAX_IMAGE_PIXELS = 25_000_000
    ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}

    default_error_messages = {
        "file_too_large": "Poster must be 5 MB or smaller.",
        "invalid_format": "Poster must be a JPEG, PNG, or WebP image.",
        "image_too_large": "Poster dimensions are too large.",
    }

    def to_internal_value(self, data):
        """Reject oversized images and formats other than JPEG, PNG or WebP."""
        # Check size before asking Django/Pillow to process the image.
        if hasattr(data, "size") and data.size > self.MAX_FILE_SIZE:
            self.fail("file_too_large")

        image_file = super().to_internal_value(data)

        # Django's ImageField validates the image and attaches
        # the decoded image to the uploaded file.
        image = getattr(image_file, "image", None)

        if image is None or image.format not in self.ALLOWED_FORMATS:
            self.fail("invalid_format")

        width, height = image.size

        if (
            width > self.MAX_IMAGE_DIMENSION
            or height > self.MAX_IMAGE_DIMENSION
            or width * height > self.MAX_IMAGE_PIXELS
        ):
            self.fail("image_too_large")

        return image_file

    def to_representation(self, value):
        """Return the stored poster's URL, or null when no poster exists."""
        if not value:
            return None

        return value.url
    
class UserSerializer(serializers.ModelSerializer):
    """Expose account details and capabilities derived from group permissions."""

    first_name = serializers.SerializerMethodField()
    last_name = serializers.SerializerMethodField()
    capabilities = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "capabilities",
        ]

    def get_first_name(self, obj):
        """Return the proposer profile's first name when the profile exists."""
        try:
            return obj.proposer.first_name
        except Proposer.DoesNotExist:
            return None

    def get_last_name(self, obj):
        """Return the proposer profile's last name when the profile exists."""
        try:
            return obj.proposer.last_name
        except Proposer.DoesNotExist:
            return None

    def get_capabilities(self, obj):
        """Summarize which frontend actions the user's group and permissions allow."""
        is_proposer = obj.groups.filter(name="Proposer").exists()
        is_viewer = obj.groups.filter(name="Viewer").exists()

        has_proposer_profile = hasattr(obj, "proposer")

        return {
            "view_films": is_proposer or is_viewer,

            "add_films": (
                is_proposer
                and obj.has_perm("data.add_film")
            ),

            "edit_films": (
                is_proposer
                and obj.has_perm("data.change_film")
            ),

            "delete_films": (
                is_proposer
                and obj.has_perm("data.delete_film")
            ),

            "rate_films": (
                is_proposer
                and has_proposer_profile
                and obj.has_perm("data.add_rating")
                and obj.has_perm("data.change_rating")
            ),

            "view_my_ratings": (
                is_proposer
                and has_proposer_profile
            ),

            "change_password": is_proposer,
        }


class LoginSerializer(serializers.Serializer):
    """Accept login credentials without exposing the password in responses."""

    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        """Authenticate an active user and attach it to the validated input."""
        user = authenticate(
            username=attrs["username"],
            password=attrs["password"],
        )

        if user is None:
            raise serializers.ValidationError(
                "Invalid username or password."
            )

        if not user.is_active:
            raise serializers.ValidationError(
                "This account is inactive."
            )

        attrs["user"] = user
        return attrs


class CountrySerializer(serializers.ModelSerializer):
    """Expose the country identifier and name."""

    class Meta:
        model = Country
        fields = ["id", "name"]


class ProposerSerializer(serializers.ModelSerializer):
    """Expose a proposer's public identity."""

    class Meta:
        model = Proposer
        fields = ["id", "first_name", "last_name"]


class ThemeSerializer(serializers.ModelSerializer):
    """Expose a calendar theme and its month."""

    class Meta:
        model = Theme
        fields = [
            "id",
            "name",
            "year",
            "month",
            "description",
        ]

class FilmSerializer(serializers.ModelSerializer):
    """Read films with related details and write their associated records."""

    countries = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Country.objects.all(),
        source="country_objects",
        required=False,
        write_only=True,
    )

    proposer = serializers.PrimaryKeyRelatedField(
        queryset=Proposer.objects.all(),
        write_only=True,
    )

    theme = serializers.PrimaryKeyRelatedField(
        queryset=Theme.objects.all(),
        allow_null=True,
        required=False,
        write_only=True,
    )

    date_watched = serializers.DateField(
        write_only=True,
    )

    my_rating = serializers.SerializerMethodField()
    cinerating = serializers.SerializerMethodField()

    poster = RelativeImageField(allow_null=True, required=False)

    class Meta:
        model = Film
        fields = [
            "id",
            "ordinal_number",
            "name_croatian",
            "name_original",
            "director",
            "short_film",
            "title_spoken",
            "release_year",
            "length_minutes",
            "rating_imdb",
            "rating_letterboxd",
            "poster",
            "countries",
            "proposer",
            "theme",
            "date_watched",
            "my_rating",
            "cinerating",
        ]
        read_only_fields = [
            "id",
            "ordinal_number",
        ]


    def get_my_rating(self, obj):
        """Return the requesting proposer's rating, if one exists."""
        request = self.context.get("request")

        if not request or not request.user.is_authenticated:
            return None

        try:
            proposer = request.user.proposer
        except Proposer.DoesNotExist:
            return None

        return obj.ratings.filter(
            rater=proposer
        ).values_list("rating", flat=True).first()

    def get_cinerating(self, obj):
        return getattr(obj, "cinerating", None)

    
    def create(self, validated_data):
        """Create a film, its country links and its proposition atomically."""
        country_objects = validated_data.pop("country_objects", [])
        proposer = validated_data.pop("proposer")
        theme = validated_data.pop("theme", None)
        date_watched = validated_data.pop("date_watched")

        with transaction.atomic():
            # The server assigns the next ordinal instead of accepting it
            # from the client; lock the current last film while allocating it.
            last_film = (
                Film.objects
                .select_for_update()
                .order_by("-ordinal_number")
                .first()
            )

            next_ordinal = (
                last_film.ordinal_number + 1
                if last_film
                else 1
            )

            film = Film.objects.create(
                ordinal_number=next_ordinal,
                **validated_data,
            )

            FilmCountry.objects.bulk_create(
                [
                    FilmCountry(
                        film=film,
                        country=country,
                    )
                    for country in country_objects
                ]
            )

            Proposition.objects.create(
                proposer=proposer,
                film=film,
                theme=theme,
                date_watched=date_watched,
            )

        return film
    
    def update(self, instance, validated_data):
        """Update supplied film and proposition fields and replace country links."""
        country_objects = validated_data.pop("country_objects", None)

        proposition_data = {}

        for field in ["proposer", "theme", "date_watched", ]:
            if field in validated_data:
                proposition_data[field] = validated_data.pop(field)

        with transaction.atomic():
            instance = super().update(
                instance,
                validated_data,
            )

            proposition = instance.proposition

            for field, value in proposition_data.items():
                setattr(
                    proposition,
                    field,
                    value,
                )

            if proposition_data:
                proposition.save(
                    update_fields=list(
                        proposition_data.keys()
                    )
                )

            # Omitted countries are unchanged; an empty list removes all links.
            if country_objects is not None:
                FilmCountry.objects.filter(
                    film=instance,
                ).delete()

                FilmCountry.objects.bulk_create(
                    [
                        FilmCountry(
                            film=instance,
                            country=country,
                        )
                        for country in country_objects
                    ]
                )

        return instance

    
    def to_representation(self, instance):
        """Expand related IDs into country, proposer and theme response data."""
        data = super().to_representation(instance)

        proposition = instance.proposition

        data["countries"] = CountrySerializer(
            [fc.country for fc in instance.film_countries.select_related("country")],
            many=True,
        ).data

        data["proposer"] = ProposerSerializer(
            proposition.proposer
        ).data

        data["theme"] = (
            ThemeSerializer(proposition.theme).data
            if proposition.theme
            else None
        )

        data["date_watched"] = proposition.date_watched

        return data


class RatingSerializer(serializers.ModelSerializer):
    """Accept a film rating while preventing reassignment to another film."""

    class Meta:
        model = Rating
        fields = [
            "id",
            "film",
            "rating",
        ]
        read_only_fields = [
            "id",
        ]

        def validate_rating(self, value):
            """Check rating bounds; this method is on Meta, not the serializer."""
            if value < Decimal("0.5") or value > Decimal("5.0"):
                raise serializers.ValidationError(
                    "Rating must be between 0.5 and 5.0."
                )
            return value


    def validate(self, attrs):
        """Reject attempts to move an existing rating to a different film."""
        if (
            self.instance is not None
            and "film" in attrs
            and attrs["film"] != self.instance.film
        ):
            raise serializers.ValidationError({
                "film": "You cannot change the film associated with an existing rating."
            })

        return attrs



class MyRatingSerializer(serializers.ModelSerializer):
    """Expose a rating alongside its film's Croatian title."""

    name_croatian = serializers.CharField(
        source="film.name_croatian",
        read_only=True,
    )

    class Meta:
        model = Rating
        fields = [
            "id",
            "film",
            "name_croatian",
            "rating",
        ]


class FilmRatingSerializer(serializers.ModelSerializer):
    rater_name = serializers.SerializerMethodField()

    class Meta:
        model = Rating
        fields = [
            "id",
            "rater_name",
            "rating",
        ]

    def get_rater_name(self, obj):
        return str(obj.rater)


class ChangePasswordSerializer(serializers.Serializer):
    """Validate the old password, confirmation and configured password rules."""

    current_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )
    new_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )
    confirm_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate(self, attrs):
        """Check the requested password change against the authenticated user."""
        user = self.context["request"].user

        # Check the current password.
        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError({
                "current_password": "Your current password is incorrect."
            })

        # Require a different password.
        if attrs["current_password"] == attrs["new_password"]:
            raise serializers.ValidationError({
                "new_password": "Your new password must be different."
            })

        # Check password confirmation.
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({
                "confirm_password": "The passwords do not match."
            })

        # Apply Django's configured password validators.
        try:
            validate_password(attrs["new_password"], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({
                "new_password": list(exc.messages)
            })

        return attrs