from django.contrib.auth import login, logout
from rest_framework import permissions, status, generics, parsers
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from data.models import Country, Film, Proposer, Rating, Theme
from .serializers import CountrySerializer, FilmSerializer, MyRatingSerializer, ProposerSerializer, ThemeSerializer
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

class CanReviewPermission(BasePermission):
    message = "Your account is not allowed to submit ratings."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        try:
            request.user.proposer
            return True
        except ObjectDoesNotExist:
            return False        



@require_GET
@ensure_csrf_cookie
def CsrfCookie(request):
    return JsonResponse({"detail": "CSRF cookie set"})

@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        login(request, user)

        return Response(
            UserSerializer(user).data,
            status=status.HTTP_200_OK,
        )

class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        logout(request)

        return Response(status=status.HTTP_204_NO_CONTENT)

class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class FilmListCreateView(generics.ListCreateAPIView):
    queryset = Film.objects.all()
    serializer_class = FilmSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [
        parsers.JSONParser,
        parsers.MultiPartParser,
        parsers.FormParser,
    ]


class FilmDetailView(generics.RetrieveUpdateAPIView):
    queryset = Film.objects.all()
    serializer_class = FilmSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [
        parsers.JSONParser,
        parsers.MultiPartParser,
        parsers.FormParser,
    ]
class RatingCreateView(generics.CreateAPIView):
    serializer_class = RatingSerializer
    permission_classes = [CanReviewPermission]

    def perform_create(self, serializer):
        serializer.save(rater=self.request.user.proposer)


class RatingUpdateView(generics.UpdateAPIView):
    serializer_class = RatingSerializer
    permission_classes = [CanReviewPermission]

    def get_queryset(self):
        return Rating.objects.filter(
            rater=self.request.user.proposer,
        )

    def get_object(self):
        return get_object_or_404(
            self.get_queryset(),
            film_id=self.kwargs["film_id"],
        )


class MyRatingsView(generics.ListAPIView):
    serializer_class = MyRatingSerializer
    permission_classes = [CanReviewPermission]

    def get_queryset(self):
        return Rating.objects.filter(
            rater=self.request.user.proposer,
        ).select_related("film")

    
class ThemeListView(generics.ListAPIView):
    queryset = Theme.objects.all()
    serializer_class = ThemeSerializer
    permission_classes = [permissions.IsAuthenticated]

class ProposerListView(generics.ListAPIView):
    queryset = Proposer.objects.all()
    serializer_class = ProposerSerializer
    permission_classes = [permissions.IsAuthenticated]

class CountryListView(generics.ListAPIView):
    queryset = Country.objects.all()
    serializer_class = CountrySerializer
    permission_classes = [permissions.IsAuthenticated]


class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "change_password"

    def post(self, request):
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