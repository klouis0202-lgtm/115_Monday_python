import chess
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase

from .challenge_analysis import engine_configuration, request_analysis
from .challenge_scoring import CURSOR_KEY, settle_pending_answers
from .models import Challenge, ChallengeAnalysis, ChallengeAnswer, ChallengeQuestion


def cp(value):
    return {"kind": "cp", "cp": value}


def mate(distance, side="player"):
    return {"kind": "mate", "side": side, "distance": distance}


def line(move, evaluation, *reply):
    return {"move": move, "line": [move, *reply], "evaluation": evaluation}


class ChallengeScoringTest(TestCase):
    def setUp(self):
        cache.delete(CURSOR_KEY)
        self.addCleanup(cache.delete, CURSOR_KEY)
        self.player = get_user_model().objects.create_user(username="grader")
        self.challenge = Challenge.objects.create(
            host=self.player, scoring_version="1", engine_settings=engine_configuration(),
        )

    def settle(self, limit=20):
        return settle_pending_answers(limit=limit)

    def question(self, solution, *, fen=chess.STARTING_FEN, moves=(), number=1):
        return ChallengeQuestion.objects.create(
            challenge=self.challenge, number=number, position_key=str(number),
            history_fen=fen, history_moves=list(moves), solution=solution,
        )

    # spectra-scenario: blind-chess-challenges / Near-best and forced-mate answers are graded appropriately
    def test_numerical_thresholds_include_full_credit_and_partial_boundaries(self):
        question = self.question([
            line("e7e5", cp(125), "g1f3"),
            line("c7c5", cp(100), "g1f3"),
            line("e7e6", cp(25), "d2d4"),
            line("c7c6", cp(24), "d2d4"),
        ], moves=["e2e4"])
        answers = []
        for number, move in enumerate(["c7c5", "e7e6", "c7c6"]):
            player = get_user_model().objects.create_user(username=f"black-{number}")
            answers.append(ChallengeAnswer.objects.create(question=question, player=player, move=move))

        self.assertEqual(self.settle(), 3)
        for answer, score in zip(answers, [2, 1, 0], strict=True):
            answer.refresh_from_db()
            self.assertEqual(answer.score, score)
        self.assertEqual(answers[0].feedback["move"], "c5")
        self.assertEqual(answers[0].feedback["line"], ["c7c5", "g1f3"])
        self.assertIn("黑方", answers[0].feedback["comment"])
        self.assertIn("Nf3", answers[0].feedback["comment"])

    # spectra-scenario: blind-chess-challenges / Near-best and forced-mate answers are graded appropriately
    # spectra-scenario: blind-chess-challenges / Near-best and forced-mate answers are graded appropriately / Two equivalent forced wins
    def test_equivalent_wins_and_missed_mate(self):
        question = self.question([
            line("e2e4", mate(2), "e7e5"),
            line("d2d4", mate(3), "d7d5"),
            line("g1f3", mate(2, "opponent"), "d7d5"),
            line("c2c4", cp(140), "g8f6"),
        ])
        answers = []
        for number, move in enumerate(["d2d4", "g1f3", "c2c4"]):
            player = get_user_model().objects.create_user(username=f"mate-{number}")
            answers.append(ChallengeAnswer.objects.create(question=question, player=player, move=move))

        self.assertEqual(self.settle(), 3)
        for answer, score in zip(answers, [2, 0, 1], strict=True):
            answer.refresh_from_db()
            self.assertEqual(answer.score, score)
        self.assertIn("3 步內將殺", answers[0].feedback["comment"])
        self.assertIn("2 步內將殺", answers[0].feedback["comment"])

    # spectra-scenario: blind-chess-challenges / Near-best and forced-mate answers are graded appropriately
    def test_immediate_mate_gets_full_credit(self):
        question = self.question([
            line("d8h4", mate(0)),
        ], moves=["f2f3", "e7e5", "g2g4"])
        answer = ChallengeAnswer.objects.create(question=question, player=self.player, move="d8h4")
        self.assertEqual(self.settle(), 1)
        answer.refresh_from_db()
        self.assertEqual(answer.score, 2)
        self.assertEqual(answer.feedback["move"], "Qh4#")

    # spectra-scenario: blind-chess-challenges / Both players choose the same move for the same position
    def test_uncached_move_is_requested_once_and_scores_from_result(self):
        question = self.question([line("e2e4", cp(40), "e7e5")])
        other = get_user_model().objects.create_user(username="same-move")
        first = ChallengeAnswer.objects.create(question=question, player=self.player, move="d2d4")
        second = ChallengeAnswer.objects.create(question=question, player=other, move="d2d4")
        self.assertEqual(self.settle(), 0)
        self.assertEqual(ChallengeAnalysis.objects.count(), 1)
        first.refresh_from_db()
        self.assertEqual(first.move, "d2d4")
        self.assertIsNone(first.score)

        analysis = request_analysis(
            question.history_fen, question.history_moves, self.challenge.engine_settings, move="d2d4",
        )
        analysis.result = [line("d2d4", cp(5), "d7d5")]
        analysis.save(update_fields=["result"])
        self.assertEqual(self.settle(), 2)
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertEqual(first.score, 1)
        self.assertEqual(first.feedback, second.feedback)

    def test_pending_answer_does_not_starve_newer_answers(self):
        question = self.question([line("e2e4", cp(40), "e7e5")])
        other = get_user_model().objects.create_user(username="later-move")
        ChallengeAnswer.objects.create(question=question, player=self.player, move="d2d4")
        second = ChallengeAnswer.objects.create(question=question, player=other, move="e2e4")
        self.assertEqual(self.settle(limit=1), 0)
        self.assertEqual(self.settle(limit=1), 1)
        second.refresh_from_db()
        self.assertEqual(second.score, 2)
