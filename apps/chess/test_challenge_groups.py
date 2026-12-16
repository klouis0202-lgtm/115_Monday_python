from datetime import UTC, datetime, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Challenge, ChallengeQuestion, GroupApplication, RoomGroup, STARTING_FEN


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

    @patch("apps.chess.challenge_views.open_challenge")
    def test_host_form_saves_taipei_time_as_utc_and_rejects_past(self, open_challenge):
        open_challenge.return_value = self.session
        with patch("apps.chess.challenge_views.timezone.now", return_value=self.cutoff - timedelta(hours=1)):
            earlier = self.client.post(self.room, {"name": "Old", "reveal_at": "2026-12-20T17:00"})
            self.assertEqual(earlier.status_code, 400)
            opened = self.client.post(self.room, {"name": "New challenge", "reveal_at": "2026-12-20T19:00"})
        self.assertEqual(opened.status_code, 302)
        self.assertEqual(open_challenge.call_args.kwargs["reveal_at"].astimezone(UTC), self.cutoff)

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
