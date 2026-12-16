from unittest.mock import patch

import chess
from chess.engine import Cp, PovScore
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from kombu.exceptions import OperationalError
from redis.exceptions import TimeoutError as RedisTimeout

from .models import Game, GameReview, Room
from .review import review_fingerprint
from .review_store import claim_review, finish_review, save_review_progress
from .tasks import analyse_game_review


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
                             (Game.Mode.BOTH, Game.Status.LEGACY), (Game.Mode.MANUAL, Game.Status.ONGOING),
                             (Game.Mode.MANUAL, Game.Status.LEGACY), ('unknown', Game.Status.FINISHED)]:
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
        self.assertIsNotNone(claim_review(review.pk, review.attempt))
        self.assertTrue(save_review_progress(
            review.pk, review.attempt, points=dict(zip(("0", "1", "2"), points)), assessments={},
        ))
        self.assertTrue(finish_review(review.pk, review.attempt, GameReview.Status.COMPLETE, key_moves=[]))
        reopened = Client()
        reopened.force_login(self.owner)
        self.assertEqual(reopened.get(self.url).json(), {
            "state": "complete", "result": "1/2-1/2", "points": points, "key_moves": [],
        })
        self.assertEqual(reopened.post(self.url).json()["state"], "complete")
        apply_async.assert_called_once()

    @patch("apps.chess.tasks.analyse_game_review.apply_async")
    def test_saved_control_both_sides_timeline_queues_once_and_loads_key_moves(self, apply_async):
        self.game.mode = Game.Mode.BOTH
        self.game.save(update_fields=["mode"])
        points = [{"kind": "cp", "cp": score} for score in (0, 20, 240)]
        review = GameReview.objects.create(
            game=self.game, fingerprint=review_fingerprint(self.game), status=GameReview.Status.COMPLETE,
            points=dict(zip(("0", "1", "2"), points)),
        )
        other_client = Client()
        other_client.force_login(self.other)
        self.assertEqual(other_client.post(self.url).status_code, 404)
        response = self.client.get(self.url).json()
        self.assertEqual((response["state"], response["points"], response["key_moves"]), ("retry", points, []))
        apply_async.assert_not_called()

        for _ in range(2):
            response = self.client.post(self.url).json()
            self.assertEqual((response["state"], response["points"]), ("queued", points))
        self.assertEqual(GameReview.objects.count(), 1)
        review.refresh_from_db()
        apply_async.assert_called_once_with(args=(review.pk, str(review.attempt)), retry=False)

        def compare(_token, position, _seconds, *, root_moves):
            black_blunder = position.turn == chess.BLACK and root_moves == [chess.Move.from_uci("e7e5")]
            return {"score": PovScore(Cp(240 if black_blunder else 20), chess.WHITE), "pv": [root_moves[0]]}

        with patch("apps.chess.tasks.review_engine") as engine:
            engine.analyse.side_effect = compare
            analyse_game_review.run(review.pk, str(review.attempt))
        response = self.client.get(self.url).json()
        self.assertEqual((response["state"], response["points"]), ("complete", points))
        move, = response["key_moves"]
        self.assertEqual((move["index"], move["side"], move["san"], move["kind"]), (2, "black", "e5", "blunder"))
        self.assertIn("白方有利（+2.40）", move["engine_comment"])
        self.assertEqual(self.client.post(self.url).json(), response)
        apply_async.assert_called_once()

    @override_settings(CHESS_GAME_REVIEW_ENABLED=False)
    def test_disabled_review_has_no_access_or_work(self):
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.assertFalse(GameReview.objects.exists())

    # spectra-scenario: post-game-computer-review / A finished manual game receives Stockfish analysis
    @patch("apps.chess.tasks.analyse_game_review.apply_async")
    def test_manual_review_queues_on_demand_and_retries_missing_key_moves(self, apply_async):
        self.game.mode = Game.Mode.MANUAL
        self.game.save(update_fields=["mode"])
        self.assertEqual(self.client.get(self.url).json()["state"], "idle")
        self.assertFalse(GameReview.objects.exists())
        for _ in range(2):
            self.assertEqual(self.client.post(self.url).json()["state"], "queued")
        record = GameReview.objects.get(game=self.game, fingerprint=review_fingerprint(self.game))
        apply_async.assert_called_once_with(args=(record.pk, str(record.attempt)), retry=False)

        points = {"0": {"kind": "cp", "cp": 30}}
        GameReview.objects.filter(pk=record.pk).update(status=GameReview.Status.COMPLETE, points=points)
        self.assertEqual(self.client.get(self.url).json()["state"], "retry")
        self.assertEqual(self.client.post(self.url).json()["state"], "queued")
        self.assertEqual(self.client.post(self.url).json()["state"], "queued")
        record.refresh_from_db()
        self.assertEqual(record.points, points)
        apply_async.assert_called_with(args=(record.pk, str(record.attempt)), retry=False)
        self.assertEqual(apply_async.call_count, 2)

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
