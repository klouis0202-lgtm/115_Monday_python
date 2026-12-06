from unittest.mock import Mock, patch

import chess
from chess.engine import Cp, Mate, PovScore
from django.test import SimpleTestCase

from .review import review_board
from .review_moments import assess_key_moves, build_key_moves
from .test_review import recorded_game


def cp(value):
    return {'kind': 'cp', 'cp': value}


class ReviewMomentsTest(SimpleTestCase):
    def assess(self, game, points, search):
        assessments = {}
        complete = assess_key_moves(review_board(game), points, game.player_color, assessments, search, Mock())
        self.assertTrue(complete)
        return {index: entry for index, entry in assessments.items() if entry is not None}

    def test_computer_creates_the_opportunity_on_its_own_move(self):
        game = recorded_game(('e7e5', 'e2e4'), initial_fen=chess.STARTING_FEN.replace(' w ', ' b ')[:-1] + '18')
        mate = {'kind': 'mate', 'side': 'player', 'distance': 2}

        def equal_alternatives(board, root_moves):
            return {'score': PovScore(Mate(2), chess.WHITE), 'pv': [root_moves[0]]}

        selected = self.assess(game, {'0': cp(0), '1': mate, '2': mate}, equal_alternatives)
        self.assertEqual({index: decision['kind'] for index, decision in selected.items()}, {'1': 'computer_chance'})

    def test_key_defense_requires_a_matched_search_of_actual_and_alternatives(self):
        game = recorded_game(('e2e4',))
        actual = chess.Move.from_uci('e2e4')

        def search(board, root_moves):
            self.assertFalse(board.move_stack)
            self.assertEqual(board.fullmove_number, 1)
            score = 12 if list(root_moves) == [actual] else -260
            if score < 0:
                self.assertNotIn(actual, root_moves)
            return {'score': PovScore(Cp(score), chess.WHITE), 'pv': [root_moves[0]]}

        selected = self.assess(game, {'0': cp(10), '1': cp(12)}, search)
        self.assertEqual(selected['1']['kind'], 'defense')
        self.assertEqual(selected['1']['actual'], cp(12))
        self.assertEqual(selected['1']['alternative'], cp(-260))

    def test_major_blunder_requires_an_available_better_move(self):
        game = recorded_game(('e2e4',))
        actual = chess.Move.from_uci('e2e4')

        def search(board, root_moves):
            score = Mate(-2) if list(root_moves) == [actual] else Cp(0)
            return {'score': PovScore(score, chess.WHITE), 'pv': [root_moves[0]]}

        selected = self.assess(game, {'0': cp(0), '1': {'kind': 'mate', 'side': 'opponent', 'distance': 2}}, search)
        self.assertEqual(selected['1']['kind'], 'blunder')

    def test_does_not_attribute_a_change_across_a_gap(self):
        moves = ('g1f3', 'g8f6', 'f3g1', 'f6g8') * 2 + ('g1f3', 'g8f6')
        game = recorded_game(moves)
        search = Mock()
        self.assertEqual(self.assess(game, {'8': cp(30), '10': cp(-90)}, search), {})
        search.assert_not_called()

    def test_only_selected_move_gets_a_description_at_its_recorded_round(self):
        moves = ('g1f3', 'g8f6', 'f3g1', 'f6g8', 'g1f3', 'g8f6')
        game = recorded_game(moves)
        assessments = {'1': None, '5': {'kind': 'defense', 'actual': cp(10), 'alternative': cp(-270),
                                        'alternative_san': 'a3'}}
        with patch('apps.chess.review_moments.describe_move', create=True, return_value='實戰走法。') as describe:
            entries = build_key_moves(review_board(game), {'4': cp(8), '5': cp(10)}, assessments)
        describe.assert_called_once()
        self.assertEqual(len(entries), 1)
        self.assertEqual((entries[0]['index'], entries[0]['round'], entries[0]['side'], entries[0]['san']),
                         (5, 3, 'white', 'Nf3'))
        self.assertEqual(entries[0]['fact'], '實戰走法。')
        self.assertIn('a3', entries[0]['engine_comment'])

    def test_checkmate_uses_recorded_outcome_without_engine_claim(self):
        game = recorded_game(('f2f3', 'e7e5', 'g2g4', 'd8h4'), result='0-1')
        entry, = build_key_moves(review_board(game), {}, {'4': {'kind': 'checkmate'}})
        self.assertEqual((entry['round'], entry['side'], entry['san']), (2, 'black', 'Qh4#'))
        self.assertIn('黑方獲勝', entry['fact'])
        self.assertIsNone(entry['engine_comment'])
