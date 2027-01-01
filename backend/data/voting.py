from zoneinfo import ZoneInfo

from django.utils import timezone

from .models import Proposer, Theme


VOTING_TIMEZONE = ZoneInfo("Europe/Zagreb")
NO_THEME = 0


def voting_today():
    """Use Croatia's local date to identify the current election month."""
    return timezone.localdate(timezone=VOTING_TIMEZONE)


def next_month(year, month):
    """Return the calendar month that will receive this election's theme."""
    return (year + 1, 1) if month == 12 else (year, month + 1)


def eligible_proposer(user):
    """Find an active Proposer group member whose profile permits voting."""
    if not user.is_authenticated or not user.is_active:
        return None
    if not user.groups.filter(name="Proposer").exists():
        return None
    return Proposer.objects.filter(user=user, can_vote=True).first()


def tally_breakdown(proposals, ballots):
    """Collect points per choice from submitted ballots, including zeroes."""
    breakdown = {proposal.id: [] for proposal in proposals}
    breakdown[NO_THEME] = []
    for ballot in ballots:
        points = {choice: len(ballot.ranking) - index for index, choice in enumerate(ballot.ranking)}
        for choice, contributions in breakdown.items():
            # A voter cannot rank their own proposal, which contributes zero points.
            contributions.append({
                "proposer": str(ballot.proposer),
                "points": points.get(choice, 0),
            })
    return breakdown


def tally_scores(proposals, ballots):
    """Award N through 1 points to the choices on each ranked ballot."""
    return {
        choice: sum(item["points"] for item in contributions)
        for choice, contributions in tally_breakdown(proposals, ballots).items()
    }


def publish_theme(election, winner):
    """Write the result to the calendar; a winner of None means no theme.

    An existing calendar record and its film references are kept; only the
    record's name and description are overwritten.
    """
    year, month = next_month(election.year, election.month)
    Theme.objects.update_or_create(
        year=year,
        month=month,
        defaults={
            "name": winner.name if winner else "Bez teme",
            "description": winner.description if winner else "",
        },
    )


def finish_election(election, force=False):
    """Publish the winner after all votes, or when an admin closes voting.

    Callers must lock the election row inside a transaction before invoking
    this function, so simultaneous ballots and manual actions cannot race.
    """
    if election.finalized_at:
        return False
    proposals = list(election.proposals.all())
    ballots = list(election.ballots.select_related("proposer"))
    # An empty election requires an explicit admin close rather than closing itself.
    all_voted = bool(proposals) and len(ballots) == len(proposals)
    if not election.voting_open or (not force and not all_voted):
        return False

    scores = tally_scores(proposals, ballots)

    # Proposal order is submission order: ties favor the earliest proposal,
    # with the no-theme option last. This also decides a zero-vote tie.
    ordered_choices = [proposal.id for proposal in proposals] + [NO_THEME]
    winner_id = max(ordered_choices, key=lambda choice: scores[choice])
    winner = next((proposal for proposal in proposals if proposal.id == winner_id), None)
    publish_theme(election, winner)
    election.winning_proposal = winner
    election.finalized_at = timezone.now()
    election.save(update_fields=["winning_proposal", "finalized_at"])
    return True