from datetime import date
from importlib import import_module
from unittest.mock import patch

from django.apps import apps
from django.contrib.admin import site
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import RequestFactory, TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from data.models import Proposer, Theme, ThemeBallot, ThemeElection, ThemeProposal
from data.voting import finish_election


class ThemeVotingTests(TestCase):
    def setUp(self):
        """Create three eligible proposers with email addresses."""
        self.client = APIClient()
        group = Group.objects.create(name="Proposer")
        self.users = []
        self.proposers = []
        for name in ["ana", "boris", "carmen"]:
            user = get_user_model().objects.create_user(username=name, email=f"{name}@example.com")
            user.groups.add(group)
            self.users.append(user)
            self.proposers.append(Proposer.objects.create(user=user, first_name=name, last_name="Test", can_vote=True))

    def propose(self, user, name):
        """Submit a proposal as the given user on a fixed October date."""
        self.client.force_authenticate(user)
        with patch("api.voting.voting_today", return_value=date(2026, 10, 14)):
            return self.client.put("/api/theme-voting/", {"name": name, "description": "Opis", "inspiration": "Film"}, format="json")

    def vote(self, user, ranking, day=15):
        """Submit a ranked ballot as the given user on an October day."""
        self.client.force_authenticate(user)
        with patch("api.voting.voting_today", return_value=date(2026, 10, day)):
            return self.client.post("/api/theme-voting/ballot/", {"ranking": ranking}, format="json")

    def test_voting_phase_is_manually_opened(self):
        """Opening voting locks proposals and accepts ballots regardless of day."""
        self.assertEqual(self.propose(self.users[0], "Prva").status_code, 200)
        self.assertEqual(self.vote(self.users[0], [0], day=14).status_code, 400)
        election = ThemeElection.objects.get(year=2026, month=10)
        election.voting_open = True
        election.save(update_fields=["voting_open"])
        self.assertEqual(self.propose(self.users[0], "Druga").status_code, 400)
        self.assertEqual(self.vote(self.users[0], [0], day=14).data["phase"], "finished")

    def test_unfinished_voting_remains_available_across_months(self):
        """Keep an unfinished election open until voters or an admin close it."""
        self.propose(self.users[0], "Prva")
        self.propose(self.users[1], "Druga")
        election = ThemeElection.objects.get(year=2026, month=10)
        election.voting_open = True
        election.save(update_fields=["voting_open"])
        proposal = ThemeProposal.objects.get(election=election, proposer=self.proposers[1])
        self.client.force_authenticate(self.users[0])
        with patch("api.voting.voting_today", return_value=date(2026, 11, 1)):
            response = self.client.get("/api/theme-voting/")
            self.assertEqual((response.data["year"], response.data["month"]), (2026, 10))
            self.assertEqual(self.client.post("/api/theme-voting/ballot/", {"ranking": [proposal.id, 0]}, format="json").status_code, 200)
        self.assertEqual(ThemeElection.objects.count(), 1)

    def test_proposals_require_flag_and_group_and_replace_existing(self):
        """Check eligibility, replacement and the manually opened voting phase."""
        self.assertEqual(self.propose(self.users[0], "Prva").status_code, 200)
        self.assertEqual(self.propose(self.users[0], "Druga").status_code, 200)
        self.assertEqual(ThemeProposal.objects.count(), 1)
        self.assertEqual(ThemeProposal.objects.get().name, "Druga")
        self.proposers[1].can_vote = False
        self.proposers[1].save()
        self.assertEqual(self.propose(self.users[1], "Tema").status_code, 403)
        self.users[2].groups.clear()
        self.assertEqual(self.propose(self.users[2], "Tema").status_code, 403)
        election = ThemeElection.objects.get(year=2026, month=10)
        election.voting_open = True
        election.save(update_fields=["voting_open"])
        self.assertEqual(self.propose(self.users[0], "Tema").status_code, 400)

    def test_proposal_film_references_are_optional_and_replaceable(self):
        """Store and display optional film references when a proposal is replaced."""
        self.client.force_authenticate(self.users[0])
        with patch("api.voting.voting_today", return_value=date(2026, 10, 14)):
            proposal = {"name": "Tema", "description": "Opis", "reference_films": "Film A\nFilm B"}
            response = self.client.put("/api/theme-voting/", proposal, format="json")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data["proposals"][0]["reference_films"], "Film A\nFilm B")
            self.assertEqual(ThemeProposal.objects.get().reference_films, "Film A\nFilm B")
            self.assertEqual(self.client.get("/api/theme-voting/").data["proposals"][0]["reference_films"], "Film A\nFilm B")

            proposal["reference_films"] = "Film C"
            response = self.client.put("/api/theme-voting/", proposal, format="json")
            self.assertEqual(response.data["proposals"][0]["reference_films"], "Film C")
            proposal["reference_films"] = ""
            self.assertEqual(self.client.put("/api/theme-voting/", proposal, format="json").data["proposals"][0]["reference_films"], "")
            del proposal["reference_films"]
            self.assertEqual(self.client.put("/api/theme-voting/", proposal, format="json").data["proposals"][0]["reference_films"], "")

    def test_rankings_and_final_vote_publish_next_month(self):
        """Reject invalid ballots and publish the winner after the final vote."""
        for user, name in zip(self.users, ["A", "B", "C"]):
            self.assertEqual(self.propose(user, name).status_code, 200)
        proposal_ids = list(ThemeProposal.objects.values_list("id", flat=True))
        first, second, third = proposal_ids
        election = ThemeElection.objects.get(year=2026, month=10)
        election.voting_open = True
        election.save(update_fields=["voting_open"])
        self.assertEqual(self.vote(self.users[0], [first, second, 0]).status_code, 400)
        self.assertEqual(self.vote(self.users[0], [second, second, 0]).status_code, 400)
        self.assertEqual(self.vote(self.users[0], [second, 0]).status_code, 400)
        self.assertEqual(self.vote(self.users[0], [second, third, 0]).status_code, 200)
        self.assertEqual(self.vote(self.users[0], [second, third, 0]).status_code, 200)
        self.assertEqual(self.vote(self.users[1], [third, first, 0]).status_code, 200)
        self.assertFalse(Theme.objects.filter(year=2026, month=11).exists())
        response = self.vote(self.users[2], [second, first, 0])
        self.assertEqual(response.data["phase"], "finished")
        self.assertEqual(response.data["winner_id"], second)
        self.assertEqual(Theme.objects.get(year=2026, month=11).name, "B")
        self.assertEqual(ThemeBallot.objects.count(), 3)

    def test_vote_can_be_replaced_until_the_final_ballot(self):
        """Use each voter's latest valid ranking and reject edits after closing."""
        for user, name in zip(self.users, ["A", "B", "C"]):
            self.propose(user, name)
        first, second, third = list(ThemeProposal.objects.values_list("id", flat=True))
        election = ThemeElection.objects.get(year=2026, month=10)
        election.voting_open = True
        election.save(update_fields=["voting_open"])

        self.assertEqual(self.vote(self.users[0], [second, third, 0]).status_code, 200)
        response = self.vote(self.users[0], [0, second, third])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["ranking"], [0, second, third])
        self.assertEqual(response.data["ballots_count"], 1)
        self.assertEqual(self.vote(self.users[0], [second, second, 0]).status_code, 400)
        self.assertEqual(ThemeBallot.objects.get(election=election, proposer=self.proposers[0]).ranking, [0, second, third])
        with patch("api.voting.voting_today", return_value=date(2026, 10, 15)):
            self.assertEqual(self.client.get("/api/theme-voting/").data["ranking"], [0, second, third])

        self.assertEqual(self.vote(self.users[1], [third, first, 0]).status_code, 200)
        response = self.vote(self.users[2], [0, second, first])
        self.assertEqual(response.data["phase"], "finished")
        self.assertIsNone(response.data["winner_id"])
        self.assertEqual(response.data["scores"][0], 7)
        self.assertEqual(response.data["scores"][third], 4)
        self.assertEqual(self.vote(self.users[0], [second, third, 0]).status_code, 400)
        self.assertEqual(ThemeBallot.objects.get(election=election, proposer=self.proposers[0]).ranking, [0, second, third])

    def test_no_theme_can_win_and_updates_existing_calendar_entry(self):
        """Verify no-theme wins can replace an existing calendar entry."""
        self.propose(self.users[0], "Prva")
        self.propose(self.users[1], "Druga")
        first, second = list(ThemeProposal.objects.values_list("id", flat=True))
        existing = Theme.objects.create(year=2026, month=11, name="Stara tema", description="Stari opis")
        self.assertEqual(self.vote(self.users[0], [0, second], day=14).status_code, 400)
        election = ThemeElection.objects.get(year=2026, month=10)
        election.voting_open = True
        election.save(update_fields=["voting_open"])
        self.assertEqual(self.vote(self.users[2], [0, first, second]).status_code, 403)
        self.assertEqual(self.vote(self.users[0], [0, second]).status_code, 200)
        response = self.vote(self.users[1], [0, first])
        self.assertEqual(response.data["phase"], "finished")
        self.assertIsNone(response.data["winner_id"])
        self.assertEqual(response.data["scores"][0], 4)
        existing.refresh_from_db()
        self.assertEqual(existing.name, "Bez teme")
        self.assertEqual(existing.description, "")

    def test_manual_close_and_tie_are_deterministic(self):
        """Resolve tied scores by proposal order across a year boundary."""
        election = ThemeElection.objects.create(year=2026, month=12, voting_open=True)
        first = ThemeProposal.objects.create(election=election, proposer=self.proposers[0], name="Prva", description="Opis")
        second = ThemeProposal.objects.create(election=election, proposer=self.proposers[1], name="Druga", description="Opis")
        ThemeBallot.objects.create(election=election, proposer=self.proposers[0], ranking=[second.id, 0])
        ThemeBallot.objects.create(election=election, proposer=self.proposers[1], ranking=[first.id, 0])
        finish_election(election, force=True)
        election.refresh_from_db()
        self.assertEqual(election.winning_proposal_id, first.id)
        self.assertEqual(Theme.objects.get(year=2027, month=1).name, "Prva")

    def test_manual_close_with_no_proposals_selects_no_theme(self):
        """Publish no theme when an admin closes an empty election."""
        election = ThemeElection.objects.create(year=2026, month=10, voting_open=True)
        self.assertTrue(finish_election(election, force=True))
        self.assertFalse(finish_election(election, force=True))
        self.assertEqual(Theme.objects.get(year=2026, month=11).name, "Bez teme")

    def test_vote_contributions_are_revealed_only_after_finalization(self):
        """Show each voter's latest points per choice only after voting closes."""
        for user, name in zip(self.users, ["A", "B", "C"]):
            self.propose(user, name)
        first, second, third = list(ThemeProposal.objects.values_list("id", flat=True))
        election = ThemeElection.objects.get(year=2026, month=10)
        election.voting_open = True
        election.save(update_fields=["voting_open"])

        self.vote(self.users[0], [second, third, 0])
        response = self.vote(self.users[0], [0, second, third])
        self.assertIsNone(response.data["score_breakdown"])
        self.vote(self.users[1], [third, first, 0])
        response = self.vote(self.users[2], [0, second, first])
        breakdown = response.data["score_breakdown"]
        self.assertEqual(breakdown[second], [
            {"proposer": "ana Test", "points": 2},
            {"proposer": "boris Test", "points": 0},
            {"proposer": "carmen Test", "points": 2},
        ])
        self.assertEqual(breakdown[0], [
            {"proposer": "ana Test", "points": 3},
            {"proposer": "boris Test", "points": 1},
            {"proposer": "carmen Test", "points": 3},
        ])
        for choice, contributions in breakdown.items():
            self.assertEqual(sum(item["points"] for item in contributions), response.data["scores"][choice])

    def test_manual_close_reveals_only_submitted_contributions(self):
        """Leave outstanding voters out of a manually closed election's breakdown."""
        self.propose(self.users[0], "Prva")
        self.propose(self.users[1], "Druga")
        election = ThemeElection.objects.get(year=2026, month=10)
        first, second = list(election.proposals.all())
        election.voting_open = True
        election.save(update_fields=["voting_open"])
        self.vote(self.users[0], [second.id, 0])
        finish_election(election, force=True)
        with patch("api.voting.voting_today", return_value=date(2026, 10, 15)):
            response = self.client.get("/api/theme-voting/")
        self.assertEqual(response.data["score_breakdown"][first.id], [{"proposer": "ana Test", "points": 0}])
        self.assertEqual(response.data["score_breakdown"][second.id], [{"proposer": "ana Test", "points": 2}])
        self.assertEqual(response.data["score_breakdown"][0], [{"proposer": "ana Test", "points": 1}])

    def test_admin_can_reset_selected_proposals(self):
        """Reset affected elections and ballots without altering other proposals or calendar entries."""
        self.propose(self.users[0], "Prva")
        self.propose(self.users[1], "Druga")
        election = ThemeElection.objects.get(year=2026, month=10)
        first, second = list(election.proposals.all())
        election.voting_open = True
        election.save(update_fields=["voting_open"])
        self.vote(self.users[0], [second.id, 0])
        self.vote(self.users[1], [first.id, 0])
        calendar_theme = Theme.objects.get(year=2026, month=11)
        other_election = ThemeElection.objects.create(year=2026, month=9, voting_open=True)
        other_proposal = ThemeProposal.objects.create(election=other_election, proposer=self.proposers[2], name="Treća", description="Opis")
        other_ballot = ThemeBallot.objects.create(election=other_election, proposer=self.proposers[2], ranking=[0])
        admin_user = get_user_model().objects.create_superuser(username="admin", password="password")
        self.client.force_authenticate(user=None)
        self.client.force_login(admin_user)

        response = self.client.post("/admin/data/themeproposal/", {"action": "reset_proposals", "_selected_action": [first.pk]})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "All ballots for their elections will be deleted")
        self.assertTrue(ThemeProposal.objects.filter(pk=first.pk).exists())
        self.assertEqual(election.ballots.count(), 2)
        response = self.client.post("/admin/data/themeproposal/", {"action": "reset_proposals", "_selected_action": [first.pk], "confirm": "1"})
        self.assertEqual(response.status_code, 302)
        election.refresh_from_db()
        self.assertFalse(election.voting_open)
        self.assertIsNone(election.finalized_at)
        self.assertIsNone(election.winning_proposal_id)
        self.assertFalse(ThemeProposal.objects.filter(pk=first.pk).exists())
        self.assertTrue(ThemeProposal.objects.filter(pk=second.pk).exists())
        self.assertFalse(election.ballots.exists())
        self.assertTrue(ThemeProposal.objects.filter(pk=other_proposal.pk).exists())
        self.assertTrue(ThemeBallot.objects.filter(pk=other_ballot.pk).exists())
        self.assertTrue(Theme.objects.filter(pk=calendar_theme.pk, name=calendar_theme.name).exists())

    def test_reset_requires_proposal_delete_permission(self):
        """A staff member with change permission alone cannot delete proposals or ballots."""
        self.propose(self.users[0], "Prva")
        proposal = ThemeProposal.objects.get()
        staff_user = get_user_model().objects.create_user(username="staff", is_staff=True)
        staff_user.user_permissions.add(Permission.objects.get(codename="change_themeproposal"))
        self.client.force_authenticate(user=None)
        self.client.force_login(staff_user)
        response = self.client.post("/admin/data/themeproposal/", {"action": "reset_proposals", "_selected_action": [proposal.pk], "confirm": "1"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(ThemeProposal.objects.filter(pk=proposal.pk).exists())

    def test_admin_can_reset_an_empty_finalized_election(self):
        """Reset an election without proposals and allow proposals again."""
        election = ThemeElection.objects.create(year=2026, month=10, voting_open=True)
        finish_election(election, force=True)
        calendar_theme = Theme.objects.get(year=2026, month=11)
        admin_user = get_user_model().objects.create_superuser(username="admin", password="password")
        self.client.force_login(admin_user)
        admin_url = "/admin/data/themeelection/"

        response = self.client.post(admin_url, {"action": "reset_elections", "_selected_action": [election.pk]})
        self.assertEqual(response.status_code, 200)
        election.refresh_from_db()
        self.assertIsNotNone(election.finalized_at)
        response = self.client.post(admin_url, {"action": "reset_elections", "_selected_action": [election.pk], "confirm": "1"})
        self.assertEqual(response.status_code, 302)
        election.refresh_from_db()
        self.assertFalse(election.voting_open)
        self.assertIsNone(election.finalized_at)
        self.assertIsNone(election.winning_proposal_id)
        self.assertTrue(Theme.objects.filter(pk=calendar_theme.pk, name=calendar_theme.name).exists())
        self.assertEqual(self.propose(self.users[0], "Nova tema").status_code, 200)

    def test_admin_can_add_an_election_for_a_chosen_month(self):
        """Create a proposal-phase election and reject invalid or duplicate months."""
        admin_user = get_user_model().objects.create_superuser(username="admin", password="password")
        self.client.force_login(admin_user)
        add_url = "/admin/data/themeelection/add/"
        self.assertEqual(self.client.get(add_url).status_code, 200)
        response = self.client.post(add_url, {"year": 2027, "month": 2, "voting_open": "on"})
        self.assertEqual(response.status_code, 302)
        election = ThemeElection.objects.get(year=2027, month=2)
        self.assertFalse(election.voting_open)
        self.assertIsNone(election.finalized_at)
        self.assertIsNone(election.winning_proposal_id)
        self.assertEqual(self.client.post(add_url, {"year": 2027, "month": 2}).status_code, 200)
        self.assertEqual(self.client.post(add_url, {"year": 2027, "month": 13}).status_code, 200)
        self.assertEqual(self.client.post(add_url, {"year": 0, "month": 2}).status_code, 200)
        self.assertEqual(self.client.post(add_url, {"year": 10000, "month": 2}).status_code, 200)
        self.assertEqual(self.client.post(add_url, {"year": 9999, "month": 12}).status_code, 200)
        self.assertEqual(ThemeElection.objects.count(), 1)

    def test_admin_reset_clears_only_selected_election(self):
        """Remove a selected election's proposals and ballots without touching another."""
        self.propose(self.users[0], "Prva")
        self.propose(self.users[1], "Druga")
        election = ThemeElection.objects.get(year=2026, month=10)
        first, second = list(election.proposals.all())
        election.voting_open = True
        election.save(update_fields=["voting_open"])
        self.vote(self.users[0], [second.id, 0])
        self.vote(self.users[1], [first.id, 0])
        calendar_theme = Theme.objects.get(year=2026, month=11)
        other_election = ThemeElection.objects.create(year=2026, month=9, voting_open=True)
        other_proposal = ThemeProposal.objects.create(election=other_election, proposer=self.proposers[2], name="Treća", description="Opis")
        other_ballot = ThemeBallot.objects.create(election=other_election, proposer=self.proposers[2], ranking=[0])
        admin_user = get_user_model().objects.create_superuser(username="admin", password="password")
        self.client.force_authenticate(user=None)
        self.client.force_login(admin_user)
        admin_url = "/admin/data/themeelection/"

        response = self.client.post(admin_url, {"action": "reset_elections", "_selected_action": [election.pk]})
        self.assertContains(response, "All proposals and ballots")
        self.assertEqual(election.proposals.count(), 2)
        self.assertEqual(election.ballots.count(), 2)
        response = self.client.post(admin_url, {"action": "reset_elections", "_selected_action": [election.pk], "confirm": "1"})
        self.assertEqual(response.status_code, 302)
        election.refresh_from_db()
        self.assertFalse(election.voting_open)
        self.assertIsNone(election.finalized_at)
        self.assertIsNone(election.winning_proposal_id)
        self.assertFalse(election.proposals.exists())
        self.assertFalse(election.ballots.exists())
        self.assertTrue(ThemeProposal.objects.filter(pk=other_proposal.pk).exists())
        self.assertTrue(ThemeBallot.objects.filter(pk=other_ballot.pk).exists())
        self.assertTrue(Theme.objects.filter(pk=calendar_theme.pk, name=calendar_theme.name).exists())

    def test_election_reset_requires_proposal_delete_permission(self):
        """Staff cannot clear an election's proposals without deletion permission."""
        election = ThemeElection.objects.create(year=2026, month=10, voting_open=True)
        proposal = ThemeProposal.objects.create(election=election, proposer=self.proposers[0], name="Prva", description="Opis")
        staff_user = get_user_model().objects.create_user(username="staff", is_staff=True)
        staff_user.user_permissions.add(Permission.objects.get(codename="change_themeelection"))
        self.client.force_login(staff_user)
        response = self.client.post("/admin/data/themeelection/", {"action": "reset_elections", "_selected_action": [election.pk], "confirm": "1"})
        self.assertEqual(response.status_code, 302)
        election.refresh_from_db()
        self.assertTrue(election.voting_open)
        self.assertTrue(ThemeProposal.objects.filter(pk=proposal.pk).exists())

    def test_existing_ballots_keep_voting_open_during_migration(self):
        """Prevent proposal edits after migrating an existing partial election."""
        election = ThemeElection.objects.create(year=2026, month=10)
        ThemeBallot.objects.create(election=election, proposer=self.proposers[0], ranking=[0])
        migration = import_module("data.migrations.0011_themeelection_voting_open")
        migration.preserve_open_ballots(apps, None)
        election.refresh_from_db()
        self.assertTrue(election.voting_open)

    def test_admin_can_open_and_close_voting(self):
        """Use admin actions to open voting and close it with votes outstanding."""
        self.propose(self.users[0], "Prva")
        self.propose(self.users[1], "Druga")
        election = ThemeElection.objects.get(year=2026, month=10)
        admin_user = get_user_model().objects.create_superuser(username="admin", password="password")
        self.client.force_authenticate(user=None)
        self.client.force_login(admin_user)
        admin_url = "/admin/data/themeelection/"

        response = self.client.post(admin_url, {"action": "open_voting", "_selected_action": [election.pk]})
        self.assertEqual(response.status_code, 302)
        election.refresh_from_db()
        self.assertTrue(election.voting_open)
        proposal = ThemeProposal.objects.get(election=election, proposer=self.proposers[1])
        self.assertEqual(self.vote(self.users[0], [proposal.id, 0]).status_code, 200)
        election.refresh_from_db()
        self.assertIsNone(election.finalized_at)

        self.client.force_authenticate(user=None)
        self.client.force_login(admin_user)
        response = self.client.post(admin_url, {"action": "close_voting", "_selected_action": [election.pk]})
        self.assertEqual(response.status_code, 302)
        election.refresh_from_db()
        self.assertIsNotNone(election.finalized_at)
        self.assertEqual(election.winning_proposal_id, proposal.id)
        self.assertEqual(Theme.objects.get(year=2026, month=11).name, "Druga")
        self.assertEqual(self.vote(self.users[0], [0, proposal.id]).status_code, 400)
        self.assertEqual(ThemeBallot.objects.get(election=election, proposer=self.proposers[0]).ranking, [proposal.id, 0])

        self.client.force_authenticate(user=None)
        self.client.force_login(admin_user)
        self.client.post(admin_url, {"action": "open_voting", "_selected_action": [election.pk]})
        election.refresh_from_db()
        self.assertIsNotNone(election.finalized_at)

    def admin_election(self, **fields):
        """Create an election with two proposals and log in an administrator."""
        election = ThemeElection.objects.create(year=2026, month=10, **fields)
        first, second = [
            ThemeProposal.objects.create(election=election, proposer=proposer, name=name, description="Opis")
            for proposer, name in zip(self.proposers, ["Prva", "Druga"])
        ]
        self.client.force_login(get_user_model().objects.create_superuser(username="admin", password="password"))
        return election, first, second

    def test_admin_can_add_proposals_unless_finalized(self):
        """Add a proposal through the admin, but not to a finalized election."""
        election, _, _ = self.admin_election()
        add_url = "/admin/data/themeproposal/add/"
        data = {"election": election.pk, "proposer": self.proposers[2].pk, "name": "Treća", "description": "Opis"}
        self.assertEqual(self.client.get(add_url).status_code, 200)
        self.assertEqual(self.client.post(add_url, data).status_code, 302)
        proposal = ThemeProposal.objects.get(name="Treća")
        self.assertEqual(self.client.get(f"/admin/data/themeproposal/{proposal.pk}/change/").status_code, 200)

        proposal.delete()
        election.finalized_at = timezone.now()
        election.save(update_fields=["finalized_at"])
        self.assertContains(self.client.post(add_url, data), "This election is finalized")
        self.assertEqual(ThemeProposal.objects.count(), 2)

    def test_admin_can_add_and_edit_ballots(self):
        """Validate rankings, edit a ballot and finalize after the last one."""
        election, first, second = self.admin_election(voting_open=True)
        add_url = "/admin/data/themeballot/add/"
        data = {"election": election.pk, "proposer": self.proposers[0].pk}
        self.assertEqual(self.client.get(add_url).status_code, 200)
        for ranking in [f"[{first.pk}, 0]", f"[{second.pk}]", "{}", "5"]:
            self.assertEqual(self.client.post(add_url, {**data, "ranking": ranking}).status_code, 200)
        outsider = {**data, "proposer": self.proposers[2].pk, "ranking": "[0]"}
        self.assertContains(self.client.post(add_url, outsider), "has no proposal")
        self.assertEqual(self.client.post(add_url, {**data, "ranking": f"[{second.pk}, 0]"}).status_code, 302)

        ballot = ThemeBallot.objects.get()
        change_url = f"/admin/data/themeballot/{ballot.pk}/change/"
        self.assertEqual(self.client.get(change_url).status_code, 200)
        self.assertEqual(self.client.post(change_url, {"ranking": f"[0, {second.pk}]"}).status_code, 302)
        ballot.refresh_from_db()
        self.assertEqual(ballot.ranking, [0, second.pk])
        self.assertEqual(self.client.get("/admin/data/themeballot/").status_code, 200)

        data = {"election": election.pk, "proposer": self.proposers[1].pk, "ranking": f"[{first.pk}, 0]"}
        self.assertEqual(self.client.post(add_url, data).status_code, 302)
        election.refresh_from_db()
        self.assertIsNotNone(election.finalized_at)

    def test_admin_can_change_the_winner_of_a_tie(self):
        """Override a finalized winner and update the calendar theme."""
        election, first, second = self.admin_election(voting_open=True)
        finish_election(election, force=True)
        self.assertEqual(election.winning_proposal_id, first.pk)
        url = f"/admin/data/themeelection/{election.pk}/change/"
        self.assertEqual(self.client.get(url).status_code, 200)

        self.assertEqual(self.client.post(url, {"winning_proposal": second.pk}).status_code, 302)
        election.refresh_from_db()
        self.assertEqual(election.winning_proposal_id, second.pk)
        self.assertEqual(Theme.objects.get(year=2026, month=11).name, "Druga")

        self.assertEqual(self.client.post(url, {"winning_proposal": ""}).status_code, 302)
        election.refresh_from_db()
        self.assertIsNone(election.winning_proposal_id)
        self.assertEqual(Theme.objects.get(year=2026, month=11).name, "Bez teme")

    def test_admin_winner_form_rejects_an_election_reset_meanwhile(self):
        """Reject the form if the election stops being finalized after it loads."""
        election, first, second = self.admin_election(voting_open=True)
        finish_election(election, force=True)
        request = RequestFactory().post("/")
        request.user = get_user_model().objects.get(username="admin")
        model_admin = site._registry[ThemeElection]
        form_class = model_admin.get_form(request, election, change=True)
        form = form_class({"winning_proposal": second.pk}, instance=election)
        ThemeElection.objects.filter(pk=election.pk).update(finalized_at=None)
        self.assertFalse(form.is_valid())
        self.assertIn("no longer finalized", str(form.non_field_errors()))
