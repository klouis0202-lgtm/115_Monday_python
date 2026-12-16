from datetime import timedelta
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from . import challenge_scoring
from .models import Challenge, ChallengeAnswer, ChallengeInvitee, ChallengeQuestion, RoomGroup, STARTING_FEN


class OracleSettlementTests(TestCase):
    def setUp(self):
        self.players = [get_user_model().objects.create_user(username=f"oracle-result-{i}") for i in range(4)]
        self.group = RoomGroup.objects.create(owner=self.players[0], name="Results")
        self.cutoff = timezone.now() + timedelta(hours=1)
        self.trial = Challenge.objects.create(
            host=self.players[0], group=self.group, reveal_at=self.cutoff, scoring_version="2",
            invitation_key=uuid4(),
        )
        self.questions = [
            ChallengeQuestion.objects.create(
                challenge=self.trial, number=number, position_key=str(number), history_fen=STARTING_FEN,
                history_moves=[], solution=[],
            )
            for number in range(1, 6)
        ]
        for player in self.players:
            ChallengeInvitee.objects.create(challenge=self.trial, player=player)

    def answer(self, player, question, score):
        return ChallengeAnswer.objects.create(
            player=player, question=question, move="e2e4", score=score,
            feedback={"move": "e4", "comment": "", "line": ["e2e4"]} if score is not None else None,
        )

    # spectra-scenario: blind-chess-challenges / Partial and empty attempts are ranked
    def test_partial_and_zero_answer_totals_with_ties(self):
        for player in self.players[:2]:
            for question in self.questions[:4]:
                self.answer(player, question, 20)
        for question in self.questions[:2]:
            self.answer(self.players[2], question, 20)
        self.assertEqual(challenge_scoring.settle_group_trials(at=self.cutoff), 1)
        self.assertEqual(challenge_scoring.settle_group_trials(at=self.cutoff), 0)
        self.trial.refresh_from_db()
        self.assertEqual(self.trial.settled_at, self.cutoff)
        self.assertEqual([(row["player_id"], row["total"], row["rank"]) for row in self.trial.standings],
                         [(player.pk, total, rank) for player, total, rank in zip(
                             self.players, (80, 80, 40, 0), (1, 1, 3, 4), strict=True,
                         )])

    # spectra-scenario: blind-chess-challenges / Nobody opens the result page
    def test_empty_trial_settles_without_a_page_request(self):
        self.assertEqual(challenge_scoring.settle_group_trials(at=self.cutoff), 1)
        self.trial.refresh_from_db()
        self.assertEqual([(row["total"], row["rank"]) for row in self.trial.standings], [(0, 1)] * 4)

    # spectra-scenario: blind-chess-challenges / Scoring is still running at the scheduled reveal
    def test_waits_for_pending_scores_and_cutoff(self):
        answer = self.answer(self.players[1], self.questions[0], None)
        self.assertEqual(challenge_scoring.settle_group_trials(at=self.cutoff), 0)
        self.trial.refresh_from_db()
        self.assertIsNone(self.trial.standings)
        answer.score = 20
        answer.feedback = {}
        answer.save(update_fields=["score", "feedback"])
        self.assertEqual(challenge_scoring.settle_group_trials(at=self.cutoff - timedelta(seconds=1)), 0)
        self.assertEqual(challenge_scoring.settle_group_trials(at=self.cutoff), 1)
