from django.contrib.auth import login, logout
from rest_framework import permissions, status, generics, parsers
from rest_framework.response import Response
from rest_framework.views import APIView
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from data.models import Country, Film, Proposer, Rating, Theme
from .serializers import CountrySerializer, FilmSerializer, MyRatingSerializer, ProposerSerializer, ThemeSerializer
from .serializers import LoginSerializer, UserSerializer, RatingSerializer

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

class CsrfTokenView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response({"csrfToken": get_token(request)})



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
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(
            rater=self.request.user.proposer,
        )

class RatingUpdateView(generics.UpdateAPIView):
    serializer_class = RatingSerializer
    permission_classes = [permissions.IsAuthenticated]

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
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Rating.objects.filter(rater=self.request.user.proposer).select_related("film")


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
