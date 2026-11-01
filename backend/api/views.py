from django.contrib.auth import login, logout
from rest_framework import permissions, status, generics, parsers
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Avg
from django.shortcuts import get_object_or_404
from data.models import Country, Film, Proposer, Rating, Theme
from .serializers import CountrySerializer, FilmRatingSerializer, FilmSerializer, MyRatingSerializer, ProposerSerializer, ThemeSerializer
from .serializers import LoginSerializer, UserSerializer, RatingSerializer, ChangePasswordSerializer
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.permissions import BasePermission
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET
from django.contrib.auth import update_session_auth_hash
from rest_framework.throttling import ScopedRateThrottle
import os
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.exceptions import PermissionDenied



    
class CanReviewPermission(BasePermission):
    """Require a proposer profile and the permission needed for each rating action."""

    message = "Your account is not allowed to submit ratings."

    def has_permission(self, request, view):
        """Allow rating reads and writes according to group, profile and action."""
        user = request.user

        if not user or not user.is_authenticated:
            return False

        if not user.groups.filter(name="Proposer").exists():
            return False

        try:
            user.proposer
        except ObjectDoesNotExist:
            return False

        if isinstance(view, RatingCreateView):
            return user.has_perm("data.add_rating")

        if isinstance(view, RatingUpdateView):
            return user.has_perm("data.change_rating")

        if isinstance(view, MyRatingsView):
            return True

        return False     

class IsProposerOrViewer(BasePermission):
    """Restrict access to authenticated members of the application's groups."""

    message = "Your account must belong to the Proposer or Viewer group."

    def has_permission(self, request, view):
        """Check membership in either the Proposer or Viewer group."""
        user = request.user
        return (
            user.is_authenticated
            and user.groups.filter(
                name__in=["Proposer", "Viewer"]
            ).exists()
        )


class HasModelPermission(BasePermission):
    """Check the Django model permission declared by a view."""

    def has_permission(self, request, view):
        """Deny requests when no required permission is declared or granted."""
        user = request.user
        required_permission = getattr(
            view, "required_model_permission", None
        )

        return (
            user.is_authenticated
            and required_permission is not None
            and user.has_perm(required_permission)
        )


class FilmAccessPermission(BasePermission):
    """Allow group members to read films and permitted proposers to write them."""

    message = "You do not have permission to perform this action."

    def has_permission(self, request, view):
        """Select the add or change permission based on the film endpoint."""
        user = request.user

        if not user or not user.is_authenticated:
            return False

        if not user.groups.filter(
            name__in=["Proposer", "Viewer"]
        ).exists():
            return False

        if request.method in permissions.SAFE_METHODS:
            return True

        # Only Proposer group members may write.
        if not user.groups.filter(name="Proposer").exists():
            return False

        required_permission = (
            "data.add_film"
            if view.__class__.__name__ == "FilmListCreateView"
            else "data.change_film"
        )

        return user.has_perm(required_permission)

    

@require_GET
@ensure_csrf_cookie
def CsrfCookie(request):
    """Issue a CSRF cookie for subsequent session-authenticated requests."""
    return JsonResponse({"detail": "CSRF cookie set"})



@method_decorator(csrf_protect, name="dispatch")
class GuestLoginView(APIView):
    """Create a session for the configured, restricted guest account."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        """Log in only an active Viewer account that is not also a Proposer."""
        username = os.environ.get("GUEST_USERNAME", "guest")
        User = get_user_model()

        try:
            user = User.objects.get(
                username=username,
                is_active=True,
            )
        except User.DoesNotExist:
            return Response(
                {"detail": "Guest account is not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        if not user.groups.filter(name="Viewer").exists():
            return Response(
                {"detail": "Guest account must belong to the Viewer group."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        if user.groups.filter(name="Proposer").exists():
            return Response(
                {"detail": "Guest account configuration is invalid."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        login(request, user)
        return Response(UserSerializer(user).data, status=status.HTTP_200_OK)



    
@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    """Authenticate a user and start a Django session."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        """Validate credentials and return the authenticated user's capabilities."""
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        login(request, user)

        return Response(
            UserSerializer(user).data,
            status=status.HTTP_200_OK,
        )

class LogoutView(APIView):
    """End the current authenticated session."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Clear the session and return an empty response."""
        logout(request)

        return Response(status=status.HTTP_204_NO_CONTENT)

class MeView(APIView):
    """Expose the current session's user and capabilities."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Serialize the authenticated user."""
        return Response(UserSerializer(request.user).data)


class FilmListCreateView(generics.ListCreateAPIView):
    queryset = Film.objects.annotate(cinerating=Avg("ratings__rating"))
    serializer_class = FilmSerializer
    permission_classes = [FilmAccessPermission]
    parser_classes = [
        parsers.JSONParser,
        parsers.MultiPartParser,
        parsers.FormParser,
    ]


class FilmDetailView(generics.RetrieveUpdateAPIView):
    queryset = Film.objects.annotate(cinerating=Avg("ratings__rating"))
    serializer_class = FilmSerializer
    permission_classes = [FilmAccessPermission]
    parser_classes = [
        parsers.JSONParser,
        parsers.MultiPartParser,
        parsers.FormParser,
    ]
class RatingCreateView(generics.CreateAPIView):
    """Create a rating attributed to the authenticated proposer."""

    serializer_class = RatingSerializer
    permission_classes = [CanReviewPermission]

    def perform_create(self, serializer):
        """Set the rater from the session rather than client input."""
        serializer.save(rater=self.request.user.proposer)


class RatingUpdateView(generics.UpdateAPIView):
    """Update the current proposer's rating for a given film."""

    serializer_class = RatingSerializer
    permission_classes = [CanReviewPermission]

    def get_queryset(self):
        """Limit updates to ratings owned by the current proposer."""
        return Rating.objects.filter(
            rater=self.request.user.proposer,
        )

    def get_object(self):
        """Find the user's rating by film ID or return 404."""
        return get_object_or_404(
            self.get_queryset(),
            film_id=self.kwargs["film_id"],
        )


class MyRatingsView(generics.ListAPIView):
    """List only the authenticated proposer's ratings."""

    serializer_class = MyRatingSerializer
    permission_classes = [CanReviewPermission]

    def get_queryset(self):
        """Fetch the user's ratings with film details for serialization."""
        return Rating.objects.filter(
            rater=self.request.user.proposer,
        ).select_related("film")


class FilmRatingsView(generics.ListAPIView):
    serializer_class = FilmRatingSerializer
    permission_classes = [IsProposerOrViewer]

    def get_queryset(self):
        film = get_object_or_404(Film, pk=self.kwargs["film_id"])
        ratings = Rating.objects.filter(
            film=film,
        ).select_related("rater").order_by(
            "-rating",
            "rater__last_name",
            "rater__first_name",
        )

        try:
            proposer = self.request.user.proposer
        except ObjectDoesNotExist:
            return ratings

        return ratings.exclude(rater=proposer)

    
class ThemeListView(generics.ListAPIView):
    """List calendar themes for authenticated users."""

    queryset = Theme.objects.all()
    serializer_class = ThemeSerializer
    permission_classes = [permissions.IsAuthenticated]

class ProposerListView(generics.ListAPIView):
    """List proposer profiles for authenticated users."""

    queryset = Proposer.objects.all()
    serializer_class = ProposerSerializer
    permission_classes = [permissions.IsAuthenticated]

class CountryListView(generics.ListAPIView):
    """List countries for authenticated users."""

    queryset = Country.objects.all()
    serializer_class = CountrySerializer
    permission_classes = [permissions.IsAuthenticated]


class ChangePasswordView(APIView):
    """Allow proposers to change their password with rate limiting."""

    permission_classes = [IsProposerOrViewer]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "change_password"

    def post(self, request):
        """Validate the password change and preserve the current session."""
        if not request.user.groups.filter(name="Proposer").exists():
            raise PermissionDenied(
                "Guest accounts cannot change passwords."
            )
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)

        request.user.set_password(
            serializer.validated_data["new_password"]
        )
        request.user.save(update_fields=["password"])

        # Keep the current session logged in.
        update_session_auth_hash(request, request.user)

        return Response(
            {"detail": "Password updated successfully."},
            status=status.HTTP_200_OK,
        )