from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Challenge, ChallengeAnswer, ChallengeQuestion, GroupApplication, RoomGroup, STARTING_FEN


class GroupChallengeResultTest(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.host = users.create_user(username="rank-host")
        self.tied = users.create_user(username="rank-tied")
        self.third = users.create_user(username="rank-third")
        self.incomplete = users.create_user(username="rank-incomplete")
        self.group = RoomGroup.objects.create(name="Result group", owner=self.host)
        for player in (self.tied, self.third, self.incomplete):
            GroupApplication.objects.create(group=self.group, applicant=player, status=GroupApplication.Status.APPROVED)
        self.cutoff = timezone.now() + timedelta(minutes=30)
        self.session = Challenge.objects.create(
            host=self.host, group=self.group, reveal_at=self.cutoff, scoring_version="1",
        )
        self.questions = [
            ChallengeQuestion.objects.create(
                challenge=self.session, number=number, position_key=str(number), history_fen=STARTING_FEN,
                history_moves=[], solution=[{
                    "move": "e2e4", "line": ["e2e4", "e7e5"], "evaluation": {"kind": "cp", "cp": 36},
                }],
            )
            for number in range(1, 6)
        ]
        self.play = reverse("chess:challenge-play", args=[self.session.public_id])
        self.history = reverse("chess:challenge-history", args=[self.session.public_id])
        self.client.force_login(self.host)

    def answer(self, player, question, score):
        return ChallengeAnswer.objects.create(
            question=question, player=player, move="e2e4", score=score,
            feedback={"move": "e4", "line": ["e2e4"], "comment": "作答變化 e4。"} if score is not None else None,
        )

    # spectra-scenario: blind-chess-challenges / Scoring is still running at the scheduled reveal
    def test_cutoff_reveals_solution_before_all_ranking_scores_are_ready(self):
        for question in self.questions:
            self.answer(self.tied, question, None)
        self.assertNotContains(self.client.get(self.play), "e7e5")
        with patch("apps.chess.challenge_views.timezone.now", return_value=self.cutoff):
            page = self.client.get(self.play)
        self.assertEqual(page.context["result"]["recommended"], "e4")
        self.assertIsNone(page.context["standings"])
        self.assertContains(page, 'data-state="ranking-pending"')

    # spectra-scenario: blind-chess-challenges / Complete participants tie and another participant is incomplete
    def test_competition_ranks_and_incomplete_private_history(self):
        for question in self.questions:
            for player, score in [(self.host, 2), (self.tied, 2), (self.third, 1)]:
                self.answer(player, question, score)
        self.answer(self.incomplete, self.questions[0], 2)
        with patch("apps.chess.challenge_views.timezone.now", return_value=self.cutoff):
            page = self.client.get(self.play)
            self.assertEqual([(row["rank"], row["total"]) for row in page.context["standings"]],
                             [(1, 10), (1, 10), (3, 5)])
            self.client.force_login(self.incomplete)
            history = self.client.get(self.history, {"question": 1})
        self.assertTrue(history.context["incomplete"])
        self.assertEqual(history.context["result"]["submitted"], "e4")
        self.assertNotContains(history, 'data-state="ranking-complete"')

    # spectra-scenario: blind-chess-challenges / A player without current group eligibility requests the room
    def test_removed_participant_can_reopen_only_their_own_revealed_history(self):
        self.answer(self.incomplete, self.questions[0], 2)
        GroupApplication.objects.filter(group=self.group, applicant=self.incomplete).update(
            status=GroupApplication.Status.REMOVED,
        )
        self.client.force_login(self.incomplete)
        self.assertEqual(self.client.get(self.history).status_code, 404)
        with patch("apps.chess.challenge_views.timezone.now", return_value=self.cutoff):
            self.assertEqual(self.client.get(self.play).status_code, 404)
            history = self.client.get(self.history, {"question": 1})
            self.assertEqual(history.context["result"]["submitted"], "e4")
            self.assertNotIn("standings", history.context)
            home = self.client.get(reverse("chess:challenge-home"))
            self.assertContains(home, self.history)
