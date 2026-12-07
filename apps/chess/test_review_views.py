from unittest.mock import patch

import chess
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from kombu.exceptions import OperationalError
from redis.exceptions import TimeoutError as RedisTimeout

from .models import Game, GameReview, Room
from .review_store import claim_review, save_review_progress


class GameReviewViewTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model()
        cls.owner = users.objects.create_user(username="review-view-owner")
        cls.other = users.objects.create_user(username="review-view-outsider")
        room = Room.objects.create(name="Review view", code="review-view", owner=cls.owner)
        board = chess.Board()
        moves = ["e2e4", "e7e5"]
        for move in moves:
            board.push_uci(move)
        cls.game = Game.objects.create(
            room=room, mode=Game.Mode.COMPUTER, status=Game.Status.FINISHED,
            moves=moves, current_fen=board.fen(), result=Game.Result.DRAW,
        )

    def setUp(self):
        self.client.force_login(self.owner)
        self.url = f"/chess/games/{self.game.pk}/review/"

    def test_get_returns_saved_result_without_creating_work(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "state": "idle", "result": "1/2-1/2", "points": [], "key_moves": [],
        })
        self.assertFalse(GameReview.objects.exists())

    def test_nonowner_or_ineligible_game_has_no_review(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.client.force_login(self.owner)
        for mode, status in [(Game.Mode.BOTH, Game.Status.ONGOING), (Game.Mode.COMPUTER, Game.Status.ONGOING),
                             (Game.Mode.BOTH, Game.Status.LEGACY), ('unknown', Game.Status.FINISHED)]:
            with self.subTest(mode=mode, status=status):
                Game.objects.filter(pk=self.game.pk).update(mode=mode, status=status)
                self.assertEqual(self.client.get(self.url).status_code, 404)
                self.assertEqual(self.client.post(self.url).status_code, 404)
        self.assertFalse(GameReview.objects.exists())

    @patch("apps.chess.tasks.analyse_game_review.apply_async")
    def test_finished_control_both_sides_can_queue_review_and_load_completed_result(self, apply_async):
        Game.objects.filter(pk=self.game.pk).update(mode=Game.Mode.BOTH)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"state": "idle", "result": "1/2-1/2", "points": [], "key_moves": []})
        self.assertFalse(GameReview.objects.exists())

        self.assertEqual(self.client.post(self.url).json()["state"], "queued")
        review = GameReview.objects.get(game=self.game)
        apply_async.assert_called_once_with(args=(review.pk, str(review.attempt)), retry=False)
        points = [{"kind": "cp", "cp": 0}, {"kind": "cp", "cp": 120}, {"kind": "cp", "cp": -30}]
        GameReview.objects.filter(pk=review.pk).update(
            status=GameReview.Status.COMPLETE, points=dict(zip(("0", "1", "2"), points)),
        )
        reopened = Client()
        reopened.force_login(self.owner)
        self.assertEqual(reopened.get(self.url).json(), {
            "state": "complete", "result": "1/2-1/2", "points": points, "key_moves": [],
        })
        self.assertEqual(reopened.post(self.url).json()["state"], "complete")
        apply_async.assert_called_once()

    @override_settings(CHESS_GAME_REVIEW_ENABLED=False)
    def test_disabled_review_has_no_access_or_work(self):
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.assertFalse(GameReview.objects.exists())

    @patch("apps.chess.tasks.analyse_game_review.apply_async")
    def test_post_dispatches_once_and_get_returns_aligned_progress(self, apply_async):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["state"], "queued")
        self.assertEqual(response.json()["result"], "1/2-1/2")
        review = GameReview.objects.get(game=self.game)
        apply_async.assert_called_once_with(args=(review.pk, str(review.attempt)), retry=False)

        self.assertEqual(self.client.post(self.url).json()["state"], "queued")
        self.assertEqual(GameReview.objects.count(), 1)
        apply_async.assert_called_once()

        self.assertIsNotNone(claim_review(review.pk, review.attempt))
        first = {"kind": "centipawn", "centipawn": 30}
        last = {"kind": "centipawn", "centipawn": -90}
        self.assertTrue(save_review_progress(
            review.pk, review.attempt, points={"0": first, "2": last}, assessments={},
        ))
        progress = self.client.get(self.url).json()
        self.assertEqual(progress["state"], "running")
        self.assertEqual(progress["points"], [first, None, last])
        apply_async.assert_called_once()

    @patch("apps.chess.tasks.analyse_game_review.apply_async")
    def test_broker_failure_keeps_result_and_post_can_retry(self, apply_async):
        for error in (OperationalError("broker unavailable"), RedisTimeout("broker timed out")):
            with self.subTest(error=type(error)):
                apply_async.side_effect = error
                failure = self.client.post(self.url)
                self.assertEqual(failure.status_code, 200)
                self.assertEqual(failure.json()["state"], "retry")
                self.assertEqual(failure.json()["result"], "1/2-1/2")
                self.assertEqual(GameReview.objects.get(game=self.game).status, GameReview.Status.RETRY)
        apply_async.side_effect = None
        self.assertEqual(self.client.post(self.url).json()["state"], "queued")
        self.assertEqual(apply_async.call_count, 3)
