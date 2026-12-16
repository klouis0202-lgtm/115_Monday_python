from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Game, GroupApplication, GroupGameShare, Room, RoomGroup, WeeklyOracleBoard


class GroupHomeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.admin = users.create_user(username="temple-admin")
        cls.member = users.create_user(username="temple-member")
        cls.pending = users.create_user(username="temple-pending")
        cls.group = RoomGroup.objects.create(name="Temple", owner=cls.admin)
        GroupApplication.objects.create(
            group=cls.group, applicant=cls.member, status=GroupApplication.Status.APPROVED,
        )
        cls.application = GroupApplication.objects.create(group=cls.group, applicant=cls.pending)
        cls.home = reverse("chess:group-detail", args=[cls.group.pk])

    # spectra-scenario: group-home-presentation / A member opens chat from a narrow viewport
    def test_member_shortcuts_reach_existing_group_content(self):
        self.client.force_login(self.member)
        response = self.client.get(self.home)
        self.assertContains(response, 'href="#group-chat"')
        self.assertContains(response, 'id="group-chat"')
        self.assertContains(response, 'data-chat-form')
        self.assertContains(response, 'data-chat-expand')
        self.assertContains(response, 'href="#group-shared-games"')
        self.assertContains(response, 'id="group-shared-games"')
        for route in ("group-room-create", "challenge-group", "group-shared-games"):
            self.assertContains(response, f'href="{reverse(f"chess:{route}", args=[self.group.pk])}"')
        self.assertNotContains(response, 'id="group-applications"')

    # spectra-scenario: group-home-presentation / A management notification still reaches its destination
    def test_review_redirect_reaches_existing_management_section(self):
        self.client.force_login(self.admin)
        url = reverse("chess:group-application-review", args=[self.group.pk, self.application.pk])
        response = self.client.post(url, {"decision": "approved"}, follow=True)
        self.assertEqual(response.redirect_chain, [(self.home + "#group-applications", 302)])
        self.assertContains(response, 'id="group-applications"')
        self.assertContains(response, 'id="group-members"')
        self.assertContains(response, 'href="#group-applications"')

    # spectra-scenario: group-home-presentation / Removed and revoked shares are excluded
    def test_preview_source_marks_only_currently_available_group_shares(self):
        self.client.force_login(self.member)
        room = Room.objects.create(owner=self.admin, name="Source room")
        visible_game = Game.objects.create(room=room, name="Visible", status=Game.Status.FINISHED)
        revoked_game = Game.objects.create(room=room, name="Revoked", status=Game.Status.FINISHED)
        visible = GroupGameShare.objects.create(group=self.group, game=visible_game, sharer=self.admin)
        revoked = GroupGameShare.objects.create(group=self.group, game=revoked_game, sharer=self.admin)
        revoked_url = reverse("chess:group-game-replay", args=[self.group.pk, revoked.pk])
        revoked.delete()
        response = self.client.get(reverse("chess:group-shared-games", args=[self.group.pk]))
        self.assertContains(response, f'data-shared-list="{self.group.pk}"')
        self.assertContains(response, 'data-share-entry', count=1)
        self.assertContains(response, reverse("chess:group-game-replay", args=[self.group.pk, visible.pk]))
        self.assertNotContains(response, revoked_url)

    def render_board(self, state, standings):
        self.client.force_login(self.member)
        weekly_board = {
            "state": state, "current": True, "starts_on": date(2026, 12, 13),
            "ends_on": date(2026, 12, 19), "standings": standings,
        }
        with patch("apps.chess.views.current_week_context", return_value={"weekly_board": weekly_board}):
            return self.client.get(self.home)

    # spectra-scenario: group-home-presentation / Published standings have tied leaders
    def test_group_home_marks_both_tied_leaders(self):
        response = self.render_board("results", [
            {"rank": 1, "name": "First", "score": "91", "count": 2},
            {"rank": 1, "name": "Tied", "score": "91", "count": 1},
            {"rank": 3, "name": "Third", "score": "89", "count": 4},
        ])
        self.assertContains(response, 'data-weekly-leader', count=2)
        rows = response.content.decode().split("<tr")
        self.assertEqual(
            [name for name in ("First", "Tied", "Third")
             if any(name in row and "data-weekly-leader" in row for row in rows)],
            ["First", "Tied"],
        )

    def test_archived_standings_mark_both_tied_leaders(self):
        self.client.force_login(self.member)
        week = WeeklyOracleBoard.objects.create(group=self.group, starts_on=date(2026, 1, 4), standings=[
            {"rank": 1, "name": "First", "score": "91", "count": 2},
            {"rank": 1, "name": "Tied", "score": "91", "count": 1},
            {"rank": 3, "name": "Third", "score": "89", "count": 4},
        ])
        response = self.client.get(reverse("chess:weekly-oracle", args=[self.group.pk, week.starts_on.isoformat()]))
        rows = response.content.decode().split("<tr")
        self.assertEqual(
            [name for name in ("First", "Tied", "Third")
             if any(name in row and "data-weekly-leader" in row for row in rows)],
            ["First", "Tied"],
        )

    # spectra-scenario: group-home-presentation / Standings are pending or empty
    def test_pending_and_empty_states_do_not_display_a_leader(self):
        for state, standings in (("pending", None), ("empty", [])):
            with self.subTest(state=state):
                response = self.render_board(state, standings)
                self.assertContains(response, f'data-board-state="{state}"')
                self.assertNotContains(response, 'data-weekly-leader')
