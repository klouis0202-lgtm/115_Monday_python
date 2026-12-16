from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Challenge, ChallengeAnswer, ChallengeQuestion, STARTING_FEN
from .tasks import process_chess_challenges


class SoloRevealTest(TestCase):
    def setUp(self):
        self.player = get_user_model().objects.create_user(username="solo-review-player")
        self.session = Challenge.objects.create(host=self.player, scoring_version="1")
        self.questions = [
            ChallengeQuestion.objects.create(
                challenge=self.session, number=number, position_key=str(number), history_fen=STARTING_FEN,
                history_moves=[], solution=[{
                    "move": "e2e4", "line": ["e2e4", "e7e5"], "evaluation": {"kind": "cp", "cp": 36},
                }],
            )
            for number in range(1, 6)
        ]
        self.view = reverse("chess:challenge-play", args=[self.session.public_id])
        self.client.force_login(self.player)

    # spectra-scenario: blind-chess-challenges / The last move is accepted while scoring is pending
    def test_fifth_move_reveals_only_after_background_settlement_and_can_reopen(self):
        for question in self.questions[:4]:
            ChallengeAnswer.objects.create(question=question, player=self.player, move="e2e4")
        self.assertNotContains(self.client.get(self.view), 'data-state="scoring"')
        endpoint = reverse("chess:challenge-answer", args=[self.session.public_id, 5])
        self.assertEqual(self.client.post(endpoint, {"move": "e2e4"}).status_code, 200)
        self.assertContains(self.client.get(self.view), 'data-state="scoring"')
        self.assertEqual(ChallengeAnswer.objects.filter(player=self.player).count(), 5)

        with patch("apps.chess.challenge_sessions.refresh_pool"), patch("apps.chess.challenge_analysis.analyze_pending"):
            process_chess_challenges.run()

        with override_settings(STOCKFISH_REVIEW_VERSION="future-version"):
            result = self.client.get(self.view, {"question": 2})
        self.assertEqual(result.context["total"], 10)
        self.assertEqual(result.context["result"]["recommended"], "e4")
        self.assertEqual(result.context["result"]["submitted"], "e4")
        self.assertEqual([position["move"] for position in result.context["replay"]["positions"]], ["", "e4", "e5"])
        self.assertContains(result, 'data-state="complete"')
