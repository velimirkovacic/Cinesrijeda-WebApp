from django.db import transaction
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from data.models import ThemeBallot, ThemeElection, ThemeProposal
from data.voting import NO_THEME, eligible_proposer, finish_election, next_month, tally_breakdown, voting_today


class ProposalInput(serializers.Serializer):
    """Validate the required theme details and optional references."""

    name = serializers.CharField(max_length=255)
    description = serializers.CharField()
    inspiration = serializers.CharField(required=False, allow_blank=True, default="")
    reference_films = serializers.CharField(required=False, allow_blank=True, default="")


class BallotInput(serializers.Serializer):
    """Accept an ordered list of proposal IDs, including 0 for no theme."""

    ranking = serializers.ListField(child=serializers.IntegerField(min_value=0), allow_empty=False)


def active_election(today):
    """Keep the oldest unfinished election available until it is closed."""
    election = ThemeElection.objects.filter(finalized_at__isnull=True).order_by("year", "month").first()
    if election is None:
        election, _ = ThemeElection.objects.get_or_create(year=today.year, month=today.month)
    return election


def election_data(election, user):
    """Build the current election view, including the user's proposal and ballot."""
    proposer = eligible_proposer(user)
    proposals = list(election.proposals.select_related("proposer"))
    own_proposal = next((item for item in proposals if proposer and item.proposer_id == proposer.id), None)
    ballot = election.ballots.filter(proposer=proposer).first() if proposer else None
    target_year, target_month = next_month(election.year, election.month)
    breakdown = tally_breakdown(proposals, election.ballots.select_related("proposer")) if election.finalized_at else None
    return {
        "year": election.year,
        "month": election.month,
        "target_year": target_year,
        "target_month": target_month,
        "phase": "finished" if election.finalized_at else "voting" if election.voting_open else "proposals",
        "eligible": proposer is not None,
        "own_proposal_id": own_proposal.id if own_proposal else None,
        "has_voted": ballot is not None,
        "ranking": ballot.ranking if ballot else None,
        "ballots_count": election.ballots.count(),
        "voters_count": len(proposals),
        "winner_id": election.winning_proposal_id,
        # Keep scores hidden until the election is finalized.
        "scores": {choice: sum(item["points"] for item in contributions) for choice, contributions in breakdown.items()} if breakdown is not None else None,
        "score_breakdown": breakdown,
        "proposals": [
            {
                "id": item.id,
                "name": item.name,
                "description": item.description,
                "inspiration": item.inspiration,
                "reference_films": item.reference_films,
                "proposer": str(item.proposer),
            }
            for item in proposals
        ],
    }


class ThemeElectionView(APIView):
    """Read the current election or replace the caller's monthly proposal."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Return the unfinished election or create one for the current month."""
        today = voting_today()
        election = active_election(today)
        return Response(election_data(election, request.user))

    def put(self, request):
        """Save one proposal per eligible proposer before voting is opened."""
        proposer = eligible_proposer(request.user)
        if not proposer:
            return Response({"detail": "Nemate dopuštenje za predlaganje teme."}, status=status.HTTP_403_FORBIDDEN)
        serializer = ProposalInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        today = voting_today()
        with transaction.atomic():
            election = active_election(today)
            # Serialize proposal writes with ballot submission and finalization.
            election = ThemeElection.objects.select_for_update().get(pk=election.pk)
            if election.finalized_at:
                return Response({"detail": "Glasanje je završeno."}, status=status.HTTP_400_BAD_REQUEST)
            if election.voting_open:
                return Response({"detail": "Predlaganje tema je završeno."}, status=status.HTTP_400_BAD_REQUEST)
            ThemeProposal.objects.update_or_create(
                election=election, proposer=proposer, defaults=serializer.validated_data,
            )
            return Response(election_data(election, request.user))


class ThemeBallotView(APIView):
    """Accept or replace a complete ranked ballot from a proposal author."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Validate and record the ranking, then finalize if everyone has voted."""
        proposer = eligible_proposer(request.user)
        if not proposer:
            return Response({"detail": "Nemate dopuštenje za glasanje."}, status=status.HTTP_403_FORBIDDEN)
        serializer = BallotInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        today = voting_today()
        with transaction.atomic():
            election = active_election(today)
            election = ThemeElection.objects.select_for_update().get(pk=election.pk)
            if election.finalized_at:
                return Response({"detail": "Glasanje je završeno."}, status=status.HTTP_400_BAD_REQUEST)
            if not election.voting_open:
                return Response({"detail": "Glasanje još nije započelo."}, status=status.HTTP_400_BAD_REQUEST)
            proposals = list(election.proposals.all())
            if not any(item.proposer_id == proposer.id for item in proposals):
                return Response({"detail": "Glasati mogu samo predlagatelji teme."}, status=status.HTTP_403_FORBIDDEN)
            # Rank every other proposal and the always-available no-theme option.
            expected = {item.id for item in proposals if item.proposer_id != proposer.id} | {NO_THEME}
            ranking = serializer.validated_data["ranking"]
            if len(ranking) != len(expected) or set(ranking) != expected:
                return Response({"detail": "Poredajte sve ponuđene teme, bez vlastite teme."}, status=status.HTTP_400_BAD_REQUEST)
            # A revision replaces the prior ballot; only its latest ranking is tallied.
            ThemeBallot.objects.update_or_create(
                election=election, proposer=proposer, defaults={"ranking": ranking},
            )
            finish_election(election)
            return Response(election_data(election, request.user))