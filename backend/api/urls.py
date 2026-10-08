from django.urls import path

from .views import ProposerListView, ThemeListView, CountryListView, CsrfTokenView, LoginView, LogoutView, MeView, FilmListCreateView, FilmDetailView, MyRatingsView, RatingCreateView, RatingUpdateView

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("auth/csrf/", CsrfTokenView.as_view(), name="csrf"),
    path("films/", FilmListCreateView.as_view(), name="film-list"),
    path("films/<int:pk>/", FilmDetailView.as_view(), name="film-detail"),
    path("ratings/", RatingCreateView.as_view(), name="rating-create"),
    path("ratings/<int:film_id>/", RatingUpdateView.as_view(), name="rating-update"),
    path("ratings/me/", MyRatingsView.as_view(), name="my-ratings"),
    path("themes/", ThemeListView.as_view(), name="theme-list"),
    path("proposers/", ProposerListView.as_view(), name="proposer-list"),
    path("countries/", CountryListView.as_view(), name="country-list"),
]   