from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Game, GameReview, Room


@override_settings(CHESS_GAME_REVIEW_ENABLED=True)
class ManualEngineIsolationTest(TestCase):
    def setUp(self):
        owner = get_user_model().objects.create_user(username="manual-player")
        self.client.force_login(owner)
        room = Room.objects.create(owner=owner, name="Manual games")
        self.game = Game.objects.create(room=room, mode=Game.Mode.MANUAL)

    def post(self, route, data):
        url = reverse(f"chess:{route}", args=[self.game.pk])
        return self.client.post(url, data, content_type="application/json")

    @patch("apps.chess.gameplay.manager")
    def test_manual_rejects_direct_engine_requests(self, manager):
        session = self.client.session
        session["engine_leases"] = {"old-token": self.game.pk}
        session.save()
        manager.start.return_value = "test-token"
        manager.renew.return_value = True
        manager.stop.return_value = True
        requests = (
            ("game-engine-start", {}),
            ("game-engine-lease", {"token": "old-token", "action": "renew"}),
            ("game-engine-lease", {"token": "old-token", "action": "stop"}),
            ("game-engine-analysis", {"fen": self.game.current_fen, "token": "old-token"}),
            ("game-computer-move", {"fen": self.game.current_fen, "token": "old-token"}),
        )

        for status in (Game.Status.ONGOING, Game.Status.FINISHED):
            Game.objects.filter(pk=self.game.pk).update(status=status)
            for route, data in requests:
                with self.subTest(status=status, route=route, data=data):
                    response = self.post(route, data)
                    self.assertEqual(response.status_code, 409)
                    self.assertEqual(response.json(), {"error": "invalid_mode"})
        self.assertEqual(manager.mock_calls, [])

    # spectra-scenario: post-game-computer-review / A finished manual game receives Stockfish analysis
    @patch("apps.chess.tasks.dispatch_review")
    @patch("apps.chess.gameplay.manager")
    def test_manual_checkmate_queues_post_game_review_without_live_engine(self, manager, dispatch):
        for move in ("f2f3", "e7e5", "g2g4", "d8h4"):
            with self.captureOnCommitCallbacks(execute=True):
                response = self.post("game-move", {"move": move, "fen": self.game.current_fen})
            if move != "d8h4":
                self.assertFalse(GameReview.objects.exists())
                dispatch.assert_not_called()
            self.assertEqual(response.status_code, 200)
            self.game.refresh_from_db()
        self.assertEqual((self.game.status, self.game.result), (Game.Status.FINISHED, Game.Result.BLACK_WIN))
        review = GameReview.objects.get(game=self.game)
        self.assertEqual(review.status, GameReview.Status.QUEUED)
        self.assertEqual(self.post("game-review", {}).json()["state"], "queued")
        dispatch.assert_called_once_with(review.pk, review.attempt)
        self.assertEqual(manager.mock_calls, [])

    # spectra-scenario: post-game-computer-review / A finished manual game receives Stockfish analysis
    @patch("apps.chess.tasks.dispatch_review")
    def test_manual_draw_claim_queues_post_game_review_once(self, dispatch):
        self.game.history_fen = self.game.current_fen = "8/8/8/8/8/8/R6k/K7 w - - 100 51"
        self.game.save(update_fields=["history_fen", "current_fen"])

        with self.captureOnCommitCallbacks(execute=True):
            response = self.post("game-claim-draw", {})
        self.assertEqual(response.status_code, 200)
        self.game.refresh_from_db()
        self.assertEqual((self.game.status, self.game.result), (Game.Status.FINISHED, Game.Result.DRAW))
        review = GameReview.objects.get(game=self.game)
        self.assertEqual(review.status, GameReview.Status.QUEUED)
        self.assertEqual(self.post("game-claim-draw", {}).status_code, 400)
        dispatch.assert_called_once_with(review.pk, review.attempt)
