from types import SimpleNamespace

import chess
from chess.engine import Cp, Mate, PovScore
from django.test import SimpleTestCase

from . import review


def recorded_game(moves=(), *, initial_fen=chess.STARTING_FEN, player_color='white', result='1/2-1/2'):
    board = chess.Board(initial_fen)
    for move in moves:
        board.push_uci(move)
    return SimpleNamespace(
        history_fen=initial_fen, current_fen=board.fen(), moves=list(moves),
        player_color=player_color, result=result,
    )


class ReviewTimelineTest(SimpleTestCase):
    def test_timeline_includes_the_start_and_both_sides(self):
        game = recorded_game(('e2e4', 'e7e5'))
        positions = [
            (index, board.peek().uci() if board.move_stack else None)
            for index, board in review.replay_positions(review.review_board(game))
        ]
        self.assertEqual(positions, [(0, None), (1, 'e2e4'), (2, 'e7e5')])

    def test_black_to_move_from_a_later_round(self):
        game = recorded_game(('e7e5',), initial_fen=chess.STARTING_FEN.replace(' w ', ' b ')[:-1] + '18')
        positions = [(index, board.fullmove_number, board.turn) for index, board in
                     review.replay_positions(review.review_board(game))]
        self.assertEqual(positions, [(0, 18, chess.BLACK), (1, 19, chess.WHITE)])

    def test_scores_use_the_players_side(self):
        self.assertEqual(review.player_evaluation(PovScore(Cp(120), chess.WHITE), 'black'),
                         {'kind': 'cp', 'cp': -120})
        self.assertEqual(review.player_evaluation(PovScore(Mate(2), chess.WHITE), 'black'),
                         {'kind': 'mate', 'side': 'opponent', 'distance': 2})
        self.assertEqual(review.player_evaluation(PovScore(Mate(-3), chess.WHITE), 'black'),
                         {'kind': 'mate', 'side': 'player', 'distance': 3})
        self.assertEqual(review.player_evaluation(PovScore(Cp(120), chess.WHITE), 'white'),
                         {'kind': 'cp', 'cp': 120})

    def test_corrupt_or_mismatched_history_is_rejected(self):
        game = recorded_game(('e2e4',))
        for moves in (None, ['e2e5'], ['d2d4'], ['0000']):
            with self.subTest(moves=moves), self.assertRaises(ValueError):
                game.moves = moves
                review.review_board(game)
