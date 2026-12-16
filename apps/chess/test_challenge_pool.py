import chess
from django.contrib.auth import get_user_model
from django.test import TestCase

from . import challenge_pool
from .models import Game, GameReview, Room, RoomGroup
from .review import review_fingerprint


class ChallengePoolTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = get_user_model().objects.create_user(username="other-player")
        cls.group = RoomGroup.objects.create(name="Group", owner=cls.owner)
        cls.room = Room.objects.create(name="Private", owner=cls.owner)
        cls.group_room = Room.objects.create(name="Group room", owner=cls.owner, group=cls.group)

    def game(self, moves=("e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "a7a6", "b5a4"), **fields):
        board = chess.Board()
        for move in moves:
            board.push_uci(move)
        defaults = dict(room=self.room, moves=list(moves), current_fen=board.fen(),
                        status=Game.Status.FINISHED, result=Game.Result.DRAW)
        return Game.objects.create(**(defaults | fields))

    def review(self, game, **move):
        return GameReview.objects.create(
            game=game, fingerprint=review_fingerprint(game), status=GameReview.Status.COMPLETE,
            key_moves=[move], key_moves_complete=True,
        )

    # spectra-scenario: blind-chess-challenges / A new player receives positions from private and group games
    def test_pages_include_private_and_unshared_group_games_from_any_owner(self):
        private = self.game()
        grouped = self.game(room=self.group_room)
        self.game(status=Game.Status.ONGOING)
        another = get_user_model().objects.create_user(username="another")
        more = self.game(room=Room.objects.create(name="Other", owner=another))
        self.assertEqual(list(challenge_pool.finished_games(limit=2)), [private, grouped])
        self.assertEqual(list(challenge_pool.finished_games(after_id=grouped.pk)), [more])
        self.assertTrue(list(challenge_pool.candidate_positions(private)))
        self.assertTrue(list(challenge_pool.candidate_positions(grouped)))

    # spectra-scenario: blind-chess-challenges / Replay index identifies the position before the tested move
    # spectra-scenario: blind-chess-challenges / Replay index identifies the position before the tested move / White to move after Black's third move
    def test_key_move_uses_previous_position(self):
        game = self.game()
        question = next(challenge_pool.candidate_positions(game, self.review(game, index=7, kind="defense")))
        self.assertEqual(set(question), {"position_key", "history_fen", "history_moves"})
        self.assertEqual(len(question["history_moves"]), 6)
        board = chess.Board(question["history_fen"])
        for move in question["history_moves"]:
            board.push_uci(move)
        self.assertTrue(board.turn)
        self.assertEqual(board.piece_at(chess.A6), chess.Piece(chess.PAWN, chess.BLACK))

    def test_computer_opportunity_uses_players_reply(self):
        game = self.game(mode=Game.Mode.COMPUTER)
        candidate = next(challenge_pool.candidate_positions(game, self.review(game, index=6, kind="computer_chance")))
        self.assertEqual(candidate["history_moves"], game.moves[:6])

    def test_current_review_precedes_fallback_and_stale_review_does_not(self):
        game = self.game()
        review = self.review(game, index=3, kind="defense")
        self.assertEqual(
            next(challenge_pool.candidate_positions(game, review))["history_moves"],
            ["e2e4", "e7e5"],
        )
        review.fingerprint = "obsolete"
        self.assertEqual(
            next(challenge_pool.candidate_positions(game, review))["history_moves"],
            game.moves[:6],
        )

    def test_ineligible_game_or_corrupt_history_has_no_candidates(self):
        self.assertFalse(list(challenge_pool.candidate_positions(self.game(current_fen=chess.STARTING_FEN))))
        self.assertFalse(list(challenge_pool.candidate_positions(self.game(status=Game.Status.ONGOING))))

    def test_repeated_position_has_same_key_despite_different_clocks_and_history(self):
        moves = ("g1f3", "g8f6", "f3g1", "f6g8", "g1f3", "g8f6", "f3g1", "f6g8", "e2e4")
        candidates = list(challenge_pool.candidate_positions(self.game(moves)))
        self.assertEqual(len({candidate["position_key"] for candidate in candidates}), len(candidates))
        self.assertEqual(sum(len(candidate["history_moves"]) % 4 == 0 for candidate in candidates), 1)
