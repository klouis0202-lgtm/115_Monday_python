import json
import re
from unittest.mock import patch

import chess
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Game, GameReview, Room


@override_settings(CHESS_GAME_REVIEW_ENABLED=False)
class GameReplayTest(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="replay-owner")
        self.room = Room.objects.create(owner=self.owner, name="Replay room")
        self.client.force_login(self.owner)

    def make_game(self, initial, moves, **fields):
        board = chess.Board(initial)
        for move in moves:
            board.push_uci(move)
        return Game.objects.create(
            room=self.room, history_fen=initial, current_fen=board.fen(), moves=moves,
            **({"status": Game.Status.FINISHED, "result": Game.Result.DRAW} | fields),
        )

    def replay_url(self, game):
        return reverse("chess:game-replay", args=[game.pk])

    # spectra-scenario: chess-post-game-replay / Open a finished game and step through its moves
    # spectra-scenario: chess-post-game-replay / Review availability does not control replay
    def test_every_finished_mode_replays_without_engine_analysis(self):
        initial = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 18"
        final = "rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 19"
        for mode in Game.Mode:
            with self.subTest(mode=mode):
                game = self.make_game(initial, ["e7e5", "g1f3"], mode=mode, player_color=Game.Color.BLACK)
                url = self.replay_url(game)
                owner_page = self.client.get(reverse("chess:game-detail", args=[game.pk]))
                self.assertContains(owner_page, f'href="{url}"')
                response = self.client.get(url)
                self.assertContains(response, game.get_result_display())
                payload = re.search(r'<script id="replay-data" type="application/json">(.*?)</script>', response.content.decode())
                positions = json.loads(payload[1])["positions"]
                self.assertEqual([position["move"] for position in positions], ["", "18...e5", "19. Nf3"])
                self.assertEqual(positions[0]["fen"], initial)
                self.assertEqual(positions[-1]["fen"], final)
                self.assertEqual(re.findall(rb'data-coordinate="([a-h][1-8])"', response.content)[0], b"h1")
                self.assertNotContains(response, 'data-move-url=')
                self.assertNotContains(response, 'data-engine-start=')
                self.assertIn("no-store", response.headers["Cache-Control"])

    # spectra-scenario: chess-post-game-replay / Unavailable history
    def test_invalid_and_legacy_history_show_the_result_without_a_replay(self):
        for status in (Game.Status.FINISHED, Game.Status.LEGACY):
            game = self.make_game(chess.STARTING_FEN, [], status=status)
            Game.objects.filter(pk=game.pk).update(moves=["invalid"])
            response = self.client.get(self.replay_url(game))
            self.assertContains(response, 'id="replay-unavailable"')
            self.assertContains(response, game.get_result_display())
            self.assertNotContains(response, 'id="replay-data"')

    def test_nonowner_and_ongoing_games_cannot_use_owner_replay(self):
        ongoing = self.make_game(chess.STARTING_FEN, [], status=Game.Status.ONGOING)
        self.assertEqual(self.client.get(self.replay_url(ongoing)).status_code, 404)
        game = self.make_game(chess.STARTING_FEN, [])
        outsider = get_user_model().objects.create_user(username="replay-outsider")
        self.client.force_login(outsider)
        self.assertEqual(self.client.get(self.replay_url(game)).status_code, 404)
        self.assertEqual(self.client.get(self.replay_url(game), {"ply": "1"}).status_code, 404)

    # spectra-scenario: chess-post-game-replay / A replay opens at the selected event
    # spectra-scenario: chess-post-game-replay / The rules-based summary identifies recorded events
    def test_all_modes_show_events_and_open_at_the_selected_ply(self):
        for mode in Game.Mode:
            with self.subTest(mode=mode):
                game = self.make_game(
                    chess.STARTING_FEN, ["e2e4", "d7d5", "e4d5"],
                    mode=mode, player_color=Game.Color.BLACK,
                )
                url = self.replay_url(game)
                for ply, piece, notation in (("0", "", ""), ("2", "p", "1...d5"), ("3", "P", "2. exd5")):
                    response = self.client.get(url, {"ply": ply})
                    context = response.context
                    self.assertEqual(context["replay"]["initialPly"], int(ply))
                    self.assertEqual(context["replay"]["positions"][int(ply)]["move"], notation)
                    self.assertEqual(next(square["piece"] for square in context["squares"] if square["coordinate"] == "d5"), piece)
                    self.assertContains(response, 'data-replay-ply="3"')
                    self.assertContains(response, "吃子")

    # spectra-scenario: chess-post-game-replay / Invalid replay position
    def test_invalid_ply_falls_back_to_the_initial_board(self):
        game = self.make_game(chess.STARTING_FEN, ["e2e4"])
        for invalid in ("-1", "a1", "1.5", "2", "9" * 5000):
            with self.subTest(ply=invalid[:20]):
                response = self.client.get(self.replay_url(game), {"ply": invalid})
                self.assertEqual(response.context["replay"]["initialPly"], 0)
                self.assertContains(response, '<p id="replay-position" role="status">起始局面</p>')

    # spectra-scenario: chess-post-game-replay / The rules-based summary identifies recorded events
    # spectra-scenario: chess-post-game-replay / The rules-based summary identifies recorded events / Fool's mate
    def test_manual_analysis_renders_the_result_and_links_to_its_verified_final_move(self):
        game = self.make_game(
            chess.STARTING_FEN, ["f2f3", "e7e5", "g2g4", "d8h4"],
            mode=Game.Mode.MANUAL, result=Game.Result.BLACK_WIN,
        )
        response = self.client.get(self.replay_url(game))
        self.assertContains(response, 'id="replay-summary"')
        self.assertContains(response, '黑方將殺')
        self.assertContains(response, '<dt>白方落子</dt><dd>2</dd>', html=True)
        self.assertContains(response, '<dt>黑方落子</dt><dd>2</dd>', html=True)
        self.assertContains(response, '子力相等')
        self.assertContains(response, 'data-replay-ply="4"')
        self.assertContains(response, '2...Qh4#')
        self.assertNotContains(response, reverse("chess:game-review", args=[game.pk]))

    def test_claimed_draw_analysis_does_not_infer_a_specific_ending_reason(self):
        moves = ["g1f3", "g8f6", "f3g1", "f6g8"] * 2
        game = self.make_game(chess.STARTING_FEN, moves, mode=Game.Mode.MANUAL)
        response = self.client.get(self.replay_url(game))
        self.assertContains(response, 'id="replay-summary"')
        self.assertContains(response, '<dt>終局紀錄</dt><dd>和棋</dd>', html=True)
        self.assertNotContains(response, '五次重複局面')

    # spectra-scenario: two-sided-chess-play / Finish and review a game with Stockfish unavailable
    @override_settings(CHESS_GAME_REVIEW_ENABLED=True, STOCKFISH_PATH="missing-stockfish")
    @patch("apps.chess.tasks.dispatch_review")
    @patch("apps.chess.gameplay.manager.start", side_effect=AssertionError("Manual mode called Stockfish"))
    def test_manual_game_can_be_created_finished_and_replayed_when_stockfish_is_absent(self, start, dispatch):
        create_url = reverse("chess:game-create", args=[self.room.pk])
        response = self.client.post(create_url, {"name": "No engine", "mode": "manual", "player_color": "white"})
        game = self.room.games.get()
        self.assertRedirects(response, reverse("chess:game-detail", args=[game.pk]))
        move_url = reverse("chess:game-move", args=[game.pk])
        for move in ("f2f3", "e7e5", "g2g4", "d8h4"):
            with self.captureOnCommitCallbacks(execute=True):
                result = self.client.post(
                    move_url, {"move": move, "fen": game.current_fen}, content_type="application/json",
                )
            self.assertEqual(result.status_code, 200)
            game.refresh_from_db()
        replay_url = self.replay_url(game)
        self.assertContains(self.client.get(response.url), f'href="{replay_url}"')
        replay = self.client.get(replay_url)
        self.assertContains(replay, 'id="replay-data"')
        self.assertContains(replay, 'id="replay-summary"')
        self.assertContains(replay, '黑方將殺')
        review = GameReview.objects.get(game=game)
        self.assertEqual(review.status, GameReview.Status.QUEUED)
        start.assert_not_called()
        dispatch.assert_called_once_with(review.pk, review.attempt)
