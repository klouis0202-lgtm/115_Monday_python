from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Challenge, ChallengeInvitee, ChallengeQuestion, GroupApplication, GroupTrialEmail, RoomGroup, STARTING_FEN


class GroupChallengeTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.host = users.create_user(username="group-challenge-host")
        cls.member = users.create_user(username="group-challenge-member")
        cls.outsider = users.create_user(username="group-challenge-outsider")
        cls.group = RoomGroup.objects.create(name="Training group", owner=cls.host)
        cls.membership = GroupApplication.objects.create(
            group=cls.group, applicant=cls.member, status=GroupApplication.Status.APPROVED,
        )
        cls.cutoff = datetime(2026, 12, 20, 11, 0, tzinfo=UTC)
        cls.session = Challenge.objects.create(
            host=cls.host, group=cls.group, name="Sunday challenge", reveal_at=cls.cutoff, scoring_version="1",
        )
        for number in range(1, 6):
            ChallengeQuestion.objects.create(
                challenge=cls.session, number=number, position_key=str(number), history_fen=STARTING_FEN,
                history_moves=[], solution=[{
                    "move": "e2e4", "line": ["e2e4", "e7e5"], "evaluation": {"kind": "cp", "cp": 40},
                }],
            )

    def setUp(self):
        self.room = reverse("chess:challenge-group", args=[self.group.pk])
        self.play = reverse("chess:challenge-play", args=[self.session.public_id])
        self.answer = reverse("chess:challenge-answer", args=[self.session.public_id, 1])
        self.client.force_login(self.host)

    # spectra-scenario: blind-chess-challenges / An eligible member opens a multiplayer trial
    # spectra-scenario: blind-chess-challenges / A former member opens their personal trial history
    def test_return_links_follow_current_group_access(self):
        self.client.force_login(self.member)
        room_list = reverse("chess:room-list")
        group_detail = reverse("chess:group-detail", args=[self.group.pk])
        history = reverse("chess:challenge-history", args=[self.session.public_id])
        with patch("apps.chess.challenge_views.timezone.now", return_value=self.cutoff - timedelta(seconds=1)):
            for path in (self.room, self.play):
                with self.subTest(path=path):
                    page = self.client.get(path)
                    self.assertContains(page, f'href="{room_list}"')
                    self.assertContains(page, f'href="{group_detail}"')
            self.assertEqual(self.client.post(self.answer, {"move": "e2e4"}).status_code, 200)

        with patch("apps.chess.challenge_views.timezone.now", return_value=self.cutoff):
            for path in (self.play, history):
                with self.subTest(path=path):
                    page = self.client.get(path)
                    self.assertContains(page, f'href="{room_list}"')
                    self.assertContains(page, f'href="{group_detail}"')
            GroupApplication.objects.filter(pk=self.membership.pk).update(status=GroupApplication.Status.REMOVED)
            private_result = self.client.get(history)
            self.assertContains(private_result, f'href="{room_list}"')
            self.assertNotContains(private_result, f'href="{group_detail}"')

    @patch("apps.chess.challenge_views.open_challenge")
    def test_host_form_saves_taipei_time_as_utc_and_rejects_past(self, open_challenge):
        open_challenge.return_value = self.session
        roster = {"invitees": [self.member.pk], "invitation_key": uuid4()}
        with patch("apps.chess.challenge_views.timezone.now", return_value=self.cutoff - timedelta(hours=1)):
            earlier = self.client.post(self.room, {"name": "Old", "reveal_at": "2026-12-20T17:00", **roster})
            self.assertEqual(earlier.status_code, 400)
            opened = self.client.post(self.room, {"name": "New challenge", "reveal_at": "2026-12-20T19:00", **roster})
        self.assertEqual(opened.status_code, 302)
        self.assertEqual(open_challenge.call_args.kwargs["reveal_at"].astimezone(UTC), self.cutoff)

    # spectra-scenario: blind-chess-challenges / A roster is invalid or the creator lacks authority
    @patch("apps.chess.challenge_views.open_challenge")
    def test_rejects_invalid_rosters_before_opening(self, open_challenge):
        self.client.force_login(self.member)
        form = {"name": "New", "reveal_at": "2026-12-20T19:00", "invitation_key": uuid4()}
        with patch("apps.chess.challenge_views.timezone.now", return_value=self.cutoff - timedelta(hours=2)):
            self.assertEqual(self.client.post(self.room, form).status_code, 400)
            self.assertEqual(self.client.post(self.room, form | {"invitees": [self.outsider.pk]}).status_code, 400)
        open_challenge.assert_not_called()

    # spectra-scenario: blind-chess-challenges / An approved member invites selected members
    @patch("apps.chess.challenge_sessions.ready_positions")
    def test_approved_member_creates_once_with_explicit_roster(self, ready_positions):
        ready_positions.return_value = [
            SimpleNamespace(position_key=f"new-{number}", analysis=SimpleNamespace(
                history_fen=STARTING_FEN, history_moves=[], result=[{
                    "move": "e2e4", "line": ["e2e4"], "evaluation": {"kind": "cp", "cp": 40},
                }],
            ))
            for number in range(5)
        ]
        self.client.force_login(self.member)
        picked = {"name": "Member's trial", "reveal_at": "2026-12-20T19:00",
                  "invitation_key": uuid4(), "invitees": [self.host.pk]}
        with patch("apps.chess.challenge_views.timezone.now", return_value=self.cutoff - timedelta(hours=2)):
            first = self.client.post(self.room, picked)
            second = self.client.post(self.room, picked)
        self.assertEqual(first.status_code, 302)
        self.assertEqual(first.url, second.url)
        trial = Challenge.objects.get(host=self.member)
        self.assertEqual(trial.questions.count(), 5)
        self.assertEqual(list(trial.invitees.values_list("player_id", flat=True)), [self.host.pk])
        self.assertEqual(set(GroupTrialEmail.objects.filter(challenge=trial).values_list("kind", "recipient_id")),
                         {("invitation", self.host.pk), ("reminder", self.host.pk)})

    # spectra-scenario: blind-chess-challenges / A request arrives on the reveal boundary
    # spectra-scenario: blind-chess-challenges / A request arrives on the reveal boundary / A 19:00 cutoff in Taipei
    def test_host_and_member_receive_same_questions_and_cutoff_is_inclusive(self):
        with patch("apps.chess.challenge_views.timezone.now", return_value=self.cutoff - timedelta(seconds=1)):
            host_page = self.client.get(self.play)
            self.assertEqual(self.client.post(self.answer, {"move": "e2e4"}).status_code, 200)
            self.client.force_login(self.member)
            member_page = self.client.get(self.play)
            self.assertEqual(host_page.context["question_links"], member_page.context["question_links"])
            self.assertEqual(host_page.context["question"]["squares"], member_page.context["question"]["squares"])
        with patch("apps.chess.challenge_views.timezone.now", return_value=self.cutoff):
            self.assertEqual(self.client.post(self.answer, {"move": "d2d4"}).json(), {"error": "closed"})
            revealed = self.client.get(self.play)
            self.assertFalse(revealed.context["question"]["legal_moves"])
            self.assertEqual(revealed.context["result"]["recommended"], "e4")

    # spectra-scenario: blind-chess-challenges / A player without current group eligibility requests the room
    def test_outsider_and_removed_member_cannot_open_room_or_submit(self):
        for user in (self.outsider, self.member):
            self.membership.status = GroupApplication.Status.REMOVED
            self.membership.save(update_fields=["status"])
            self.client.force_login(user)
            self.assertEqual(self.client.get(self.room).status_code, 404)
            self.assertEqual(self.client.get(self.play).status_code, 404)
            self.assertEqual(self.client.post(self.answer, {"move": "e2e4"}).status_code, 404)

    # spectra-scenario: blind-chess-challenges / An approved member invites selected members
    # spectra-scenario: blind-chess-challenges / An invited member is removed
    def test_roster_and_group_membership_both_matter(self):
        self.session.invitation_key = uuid4()
        self.session.save(update_fields=["invitation_key"])
        with patch("apps.chess.challenge_views.timezone.now", return_value=self.cutoff - timedelta(hours=2)):
            self.client.force_login(self.member)
            self.assertNotContains(self.client.get(self.room), self.session.name)
            self.assertEqual(self.client.get(self.play).status_code, 404)
            self.assertEqual(self.client.post(self.answer, {"move": "e2e4"}).status_code, 404)
            ChallengeInvitee.objects.create(challenge=self.session, player=self.member)
            self.assertEqual(self.client.get(self.play).status_code, 200)
            GroupApplication.objects.filter(pk=self.membership.pk).update(status=GroupApplication.Status.REMOVED)
            self.assertEqual(self.client.get(self.play).status_code, 404)
            self.assertEqual(ChallengeInvitee.objects.filter(challenge=self.session).count(), 1)
            self.client.force_login(self.host)
            self.assertEqual(self.client.get(self.play).status_code, 200)
            self.assertEqual(self.client.post(self.answer, {"move": "e2e4"}).status_code, 404)
