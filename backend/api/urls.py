from django.urls import path

from .views import CsrfTokenView, LoginView, LogoutView, MeView, FilmListCreateView, FilmDetailView, MyRatingsView, RatingCreateView

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("films/", FilmListCreateView.as_view(), name="film-list"),
    path("auth/csrf/", CsrfTokenView.as_view(), name="csrf"),
    path("films/<int:pk>/", FilmDetailView.as_view(), name="film-detail"),
    path("ratings/", RatingCreateView.as_view(), name="rating-create"),
    path("my-ratings/", MyRatingsView.as_view(), name="my-ratings"),
]