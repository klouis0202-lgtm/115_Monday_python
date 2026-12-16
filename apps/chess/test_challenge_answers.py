from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth import get_user_model
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse

from .models import Challenge, ChallengeAnswer, ChallengeQuestion, STARTING_FEN


class ChallengeAnswerTest(TestCase):
    def setUp(self):
        self.host = get_user_model().objects.create_user(username="solo-player")
        self.challenge = Challenge.objects.create(host=self.host, scoring_version="1")
        self.client.force_login(self.host)
        self.play = reverse("chess:challenge-play", args=[self.challenge.public_id])
        self.answer = reverse("chess:challenge-answer", args=[self.challenge.public_id, 1])

    def question(self, fen=STARTING_FEN):
        return ChallengeQuestion.objects.create(
            challenge=self.challenge, number=1, history_fen=fen, history_moves=[],
            position_key="fixture", solution=[{"move": "e2e4", "evaluation": {"kind": "cp", "cp": 875}}],
        )

    # spectra-scenario: blind-chess-challenges / Invalid and repeated moves leave the submission consistent
    def test_valid_move_once_and_progress_survives_refresh(self):
        self.question()
        self.assertEqual(self.client.post(self.answer, {"move": "e2e5"}).status_code, 400)
        self.assertFalse(ChallengeAnswer.objects.exists())
        self.assertEqual(self.client.post(self.answer, {"move": "e2e4"}).json(), {"accepted": True, "move": "e2e4"})
        self.assertEqual(self.client.post(self.answer, {"move": "e2e4"}).status_code, 200)
        self.assertEqual(self.client.post(self.answer, {"move": "d2d4"}).status_code, 409)
        self.assertEqual(ChallengeAnswer.objects.count(), 1)
        self.assertEqual(self.client.get(self.play, {"question": 1}).context["question"]["move"], "e2e4")

    def test_special_moves_are_validated_from_the_server_board(self):
        for fen, move in (
            ("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1", "e1g1"),
            ("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 2", "e5d6"),
            ("4k3/P7/8/8/8/8/8/4K3 w - - 0 1", "a7a8n"),
        ):
            with self.subTest(move=move):
                question = self.question(fen)
                self.assertEqual(self.client.post(self.answer, {"move": move}).status_code, 200)
                self.assertEqual(question.answers.get().move, move)
                question.delete()

    def test_other_player_cannot_read_or_submit_to_solo_challenge(self):
        self.question()
        self.client.force_login(get_user_model().objects.create_user(username="unauthorized-solo-player"))
        self.assertEqual(self.client.get(self.play).status_code, 404)
        self.assertEqual(self.client.post(self.answer, {"move": "e2e4"}).status_code, 404)
        self.assertFalse(ChallengeAnswer.objects.exists())


class ConcurrentChallengeAnswerTest(TransactionTestCase):
    @skipUnlessDBFeature("has_select_for_update")
    # spectra-scenario: blind-chess-challenges / Invalid and repeated moves leave the submission consistent
    def test_concurrent_moves_for_one_question_only_store_the_winner(self):
        player = get_user_model().objects.create_user(username="concurrent-solo-player")
        challenge = Challenge.objects.create(host=player, scoring_version="1")
        question = ChallengeQuestion.objects.create(
            challenge=challenge, number=1, history_fen=STARTING_FEN, history_moves=[],
            position_key="concurrent", solution=[],
        )
        endpoint = reverse("chess:challenge-answer", args=[challenge.public_id, 1])
        clients = [Client(), Client()]
        for client in clients:
            client.force_login(player)
        barrier = Barrier(2, timeout=5)

        def submit(client, move):
            try:
                barrier.wait()
                return client.post(endpoint, {"move": move}).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = [executor.submit(submit, client, move) for client, move in zip(clients, ("e2e4", "d2d4"))]
            self.assertEqual(sorted(result.result(timeout=10) for result in results), [200, 409])
        self.assertEqual(question.answers.count(), 1)
