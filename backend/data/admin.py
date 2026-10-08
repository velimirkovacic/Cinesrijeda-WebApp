from django.contrib import admin

from .models import (
    Country,
    Film,
    FilmCountry,
    Law,
    Lawsuit,
    Proposition,
    Proposer,
    Rating,
    Theme,
)


@admin.register(Proposer)
class ProposerAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "first_name",
        "last_name",
        "user",
    )
    search_fields = (
        "first_name",
        "last_name",
        "user__username",
    )
    ordering = ("last_name", "first_name")

class FilmCountryInline(admin.TabularInline):
    model = FilmCountry
    extra = 1

class RatingInline(admin.TabularInline):
    model = Rating
    extra = 0

class PropositionInline(admin.TabularInline):
    model = Proposition
    extra = 1

@admin.register(Film)
class FilmAdmin(admin.ModelAdmin):
    list_display = (
        "ordinal_number",
        "name_croatian",
        "name_original",
        "director",
        "short_film",
        "release_year",
        "length_minutes",
        "rating_imdb",
        "rating_letterboxd",
    )
    search_fields = (
        "name_croatian",
        "name_original",
        "director",
    )
    list_filter = (
        "short_film",
        "title_spoken",
        "release_year",
    )
    ordering = ("ordinal_number",)
    inlines = [FilmCountryInline, RatingInline, PropositionInline]

@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
    )
    search_fields = ("name",)
    ordering = ("name",)




@admin.register(FilmCountry)
class FilmCountryAdmin(admin.ModelAdmin):
    list_display = (
        "film",
        "country",
    )
    search_fields = (
        "film__name_croatian",
        "film__name_original",
        "country__name",
    )
    list_filter = ("country",)


@admin.register(Theme)
class ThemeAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "year",
        "month",
        "description",
    )
    search_fields = (
        "name",
        "description",
    )
    list_filter = (
        "year",
        "month",
    )
    ordering = ("-year", "-month")


@admin.register(Proposition)
class PropositionAdmin(admin.ModelAdmin):
    list_display = (
        "film",
        "proposer",
        "theme",
        "date_watched",
    )
    search_fields = (
        "film__name_croatian",
        "film__name_original",
        "proposer__first_name",
        "proposer__last_name",
    )
    list_filter = (
        "date_watched",
        "theme",
    )
    date_hierarchy = "date_watched"
    ordering = ("-date_watched",)


@admin.register(Rating)
class RatingAdmin(admin.ModelAdmin):
    list_display = (
        "film",
        "rater",
        "rating",
    )
    search_fields = (
        "film__name_croatian",
        "film__name_original",
        "rater__first_name",
        "rater__last_name",
    )
    list_filter = (
        "rater",
        "rating",
    )
    ordering = (
        "film",
        "rater",
    )


@admin.register(Law)
class LawAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
    )
    search_fields = (
        "name",
        "text",
    )
    ordering = ("name",)


@admin.register(Lawsuit)
class LawsuitAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "defendant",
        "broken_law",
        "judgement",
        "sentence_status",
        "crime_date",
    )
    search_fields = (
        "defendant__first_name",
        "defendant__last_name",
        "broken_law__name",
        "sentence",
    )
    list_filter = (
        "judgement",
        "sentence_status",
        "broken_law",
    )
    ordering = ("-crime_date",)