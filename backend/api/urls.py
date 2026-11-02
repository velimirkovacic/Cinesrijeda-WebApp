from django.urls import path

from .voting import ThemeBallotView, ThemeElectionView
from .views import ProposerListView, ChangePasswordView, GuestLoginView, CsrfCookie, ThemeListView, CountryListView, LoginView, LogoutView, MeView, FilmListCreateView, FilmDetailView, FilmRatingsView, MyRatingsView, RatingCreateView, RatingUpdateView

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("auth/change-password/", ChangePasswordView.as_view(), name="change-password"),
    path("films/", FilmListCreateView.as_view(), name="film-list"),
    path("films/<int:film_id>/ratings/", FilmRatingsView.as_view(), name="film-ratings"),
    path("films/<int:pk>/", FilmDetailView.as_view(), name="film-detail"),
    path("ratings/", RatingCreateView.as_view(), name="rating-create"),
    path("ratings/<int:film_id>/", RatingUpdateView.as_view(), name="rating-update"),
    path("ratings/me/", MyRatingsView.as_view(), name="my-ratings"),
    path("themes/", ThemeListView.as_view(), name="theme-list"),
    path("theme-voting/", ThemeElectionView.as_view(), name="theme-election"),
    path("theme-voting/ballot/", ThemeBallotView.as_view(), name="theme-ballot"),
    path("proposers/", ProposerListView.as_view(), name="proposer-list"),
    path("countries/", CountryListView.as_view(), name="country-list"),
    path("auth/csrf/", CsrfCookie, name="csrf"),
    path("auth/guest/", GuestLoginView.as_view(), name="guest-login"),
]   