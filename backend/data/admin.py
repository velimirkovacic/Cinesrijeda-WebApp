from django import forms
from django.contrib import admin
from django.contrib.admin.helpers import ACTION_CHECKBOX_NAME
from django.db import transaction
from django.template.response import TemplateResponse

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
    ThemeElection,
    ThemeProposal,
)
from .voting import finish_election


class FilmCountryInline(admin.TabularInline):
    model = FilmCountry
    extra = 1

class RatingInline(admin.TabularInline):
    model = Rating
    extra = 0

class PropositionInline(admin.TabularInline):
    model = Proposition
    extra = 1


@admin.register(Proposer)
class ProposerAdmin(admin.ModelAdmin):
    list_display = (
        "first_name",
        "last_name",
        "user",
        "can_vote",
    )
    search_fields = (
        "first_name",
        "last_name",
        "user__username",
    )
    ordering = ("last_name", "first_name")

@admin.register(Film)
class FilmAdmin(admin.ModelAdmin):
    list_display = (
        "id",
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


class ThemeElectionForm(forms.ModelForm):
    """Validate the election month and its following calendar month."""

    year = forms.IntegerField(min_value=1, max_value=9999)

    class Meta:
        model = ThemeElection
        fields = "__all__"

    def clean(self):
        """Keep the next calendar month within the supported date range."""
        cleaned_data = super().clean()
        if cleaned_data.get("year") == 9999 and cleaned_data.get("month") == 12:
            self.add_error("year", "The following month must be within year 9999.")
        return cleaned_data


@admin.register(ThemeElection)
class ThemeElectionAdmin(admin.ModelAdmin):
    """Create, reset, open or publish elections through the admin."""

    list_display = ("year", "month", "voting_open", "finalized_at", "winning_proposal")
    form = ThemeElectionForm
    readonly_fields = ("year", "month", "voting_open", "finalized_at", "winning_proposal")
    actions = ("open_voting", "close_voting", "reset_elections")

    def get_readonly_fields(self, request, obj=None):
        """Allow choosing the month only when creating an election."""
        return self.readonly_fields if obj else ("voting_open", "finalized_at", "winning_proposal")

    def has_delete_permission(self, request, obj=None):
        """Keep elections and their ballots as a consistent record."""
        return False

    @admin.action(description="Open voting for selected elections")
    def open_voting(self, request, queryset):
        """Open proposal-phase elections without changing finalized results."""
        with transaction.atomic():
            # Admin may join the nullable winner; PostgreSQL cannot lock that outer join.
            elections = queryset.select_related(None).select_for_update().filter(finalized_at__isnull=True, voting_open=False)
            count = 0
            for election in elections:
                election.voting_open = True
                election.save(update_fields=["voting_open"])
                count += 1
        self.message_user(request, f"Opened voting for {count} election(s).")

    @admin.action(description="Close voting and publish results")
    def close_voting(self, request, queryset):
        """Publish results for open elections even if some authors did not vote."""
        with transaction.atomic():
            elections = queryset.select_related(None).select_for_update().filter(finalized_at__isnull=True, voting_open=True)
            count = sum(finish_election(election, force=True) for election in elections)
        self.message_user(request, f"Finalized {count} election(s).")

    def has_reset_permission(self, request):
        """Require election change and proposal deletion permissions."""
        return request.user.has_perm("data.change_themeelection") and request.user.has_perm("data.delete_themeproposal")

    @admin.action(permissions=["reset"], description="Reset selected elections")
    def reset_elections(self, request, queryset):
        """Clear proposals and ballots and return elections to the proposal phase."""
        if "confirm" not in request.POST:
            return TemplateResponse(request, "admin/data/themeelection/reset_confirmation.html", {
                **self.admin_site.each_context(request),
                "title": "Reset selected elections?",
                "elections": queryset.select_related(None),
                "action_checkbox_name": ACTION_CHECKBOX_NAME,
                "opts": self.model._meta,
            })
        with transaction.atomic():
            # Lock elections in a stable order, shared with ballot submission and finalization.
            elections = queryset.select_related(None).order_by("pk").select_for_update()
            count = 0
            for election in elections:
                # The protected winner must be cleared before deleting its proposal.
                election.winning_proposal = None
                election.finalized_at = None
                election.voting_open = False
                election.save(update_fields=["winning_proposal", "finalized_at", "voting_open"])
                election.ballots.all().delete()
                election.proposals.all().delete()
                count += 1
        self.message_user(request, f"Reset {count} election(s). Published calendar themes were not changed.")


@admin.register(ThemeProposal)
class ThemeProposalAdmin(admin.ModelAdmin):
    """Reset selected proposals and return affected elections to proposal mode."""

    list_display = ("name", "proposer", "election_month", "created_at")
    list_filter = ("election__year", "election__month")
    readonly_fields = ("election", "proposer", "name", "description", "inspiration", "reference_films", "created_at")
    actions = ("reset_proposals",)

    @admin.display(description="Election", ordering="election__year")
    def election_month(self, obj):
        """Identify the election month in the proposal list."""
        return f"{obj.election.year}-{obj.election.month:02d}"

    def has_add_permission(self, request):
        """Proposals are created through the voting page."""
        return False

    def has_delete_permission(self, request, obj=None):
        """Prevent deleting proposals without resetting their elections."""
        return False

    def has_reset_permission(self, request):
        """Require proposal deletion permission for this destructive action."""
        return request.user.has_perm("data.delete_themeproposal")

    @admin.action(permissions=["reset"], description="Reset selected proposals and their elections")
    def reset_proposals(self, request, queryset):
        """Remove selected proposals and invalidate all ballots in their elections."""
        if "confirm" not in request.POST:
            return TemplateResponse(request, "admin/data/themeproposal/reset_confirmation.html", {
                **self.admin_site.each_context(request),
                "title": "Reset selected proposals?",
                "proposals": queryset.select_related("proposer", "election"),
                "action_checkbox_name": ACTION_CHECKBOX_NAME,
                "opts": self.model._meta,
            })
        with transaction.atomic():
            proposal_ids = list(queryset.values_list("pk", flat=True))
            election_ids = ThemeProposal.objects.filter(pk__in=proposal_ids).values_list("election_id", flat=True)
            elections = ThemeElection.objects.filter(pk__in=election_ids).order_by("pk").select_for_update()
            count = 0
            for election in elections:
                election.winning_proposal = None
                election.finalized_at = None
                election.voting_open = False
                election.save(update_fields=["winning_proposal", "finalized_at", "voting_open"])
                # Rankings contain proposal IDs, so removing any choice invalidates every ballot.
                election.ballots.all().delete()
                deleted, _ = election.proposals.filter(pk__in=proposal_ids).delete()
                count += deleted
        self.message_user(request, f"Reset {count} proposal(s) and cleared their elections' ballots. Published calendar themes were not changed.")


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