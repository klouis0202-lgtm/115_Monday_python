from unittest.mock import patch

import chess
from chess.engine import Cp, Mate, PovScore
from django.contrib.auth import get_user_model
from django.test import TestCase

from .engine import EngineError
from .models import Game, Room
from .review_store import queue_review
from .tasks import analyse_game_review
from .test_review import recorded_game


class ReviewWorkerTest(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username='review-worker')
        self.room = Room.objects.create(owner=user, name='Review', code='review-worker')

    def make_game(self, moves, **kwargs):
        return Game.objects.create(room=self.room, mode='computer', status='finished',
                                   **vars(recorded_game(moves, **kwargs)))

    def run_review(self, game, engine_output):
        from .review import review_fingerprint

        record, attempt = queue_review(game, review_fingerprint(game))
        outputs = iter(engine_output)

        def search(token, position, seconds, *, root_moves=None):
            if root_moves is not None:
                return {'score': PovScore(Cp(0), chess.WHITE), 'pv': [root_moves[0]]}
            result = next(outputs)
            if isinstance(result, Exception):
                raise result
            return result

        with patch('apps.chess.tasks.review_engine') as engine:
            engine.renew.return_value = True
            engine.analyse.side_effect = search
            analyse_game_review.run(record.pk, str(attempt))
            engine.stop.assert_called_once_with(engine.start.return_value)
        record.refresh_from_db()
        return record, engine

    def test_replays_interruption_and_only_fills_missing_positions_on_retry(self):
        moves = ('g1f3', 'g8f6', 'f3g1', 'f6g8') * 2 + ('g1f3', 'g8f6')
        game = self.make_game(moves, player_color='black')
        regular = {'score': PovScore(Cp(-30), chess.WHITE)}
        record, _ = self.run_review(game, [regular] * 9 + [EngineError('engine_exited')])
        self.assertEqual(record.status, 'retry')
        self.assertEqual(set(record.points), {str(index) for index in range(9)})
        self.assertEqual(record.points['8'], {'kind': 'cp', 'cp': 30})
        record, engine = self.run_review(game, [regular, {'score': PovScore(Cp(90), chess.WHITE)}])
        self.assertEqual(record.status, 'complete')
        self.assertEqual(sum(not call.kwargs for call in engine.analyse.call_args_list), 2)
        self.assertEqual(record.points['10'], {'kind': 'cp', 'cp': -90})
        self.assertEqual(game.result, '1/2-1/2')

    def test_prediction_and_recorded_mate_are_separate(self):
        game = self.make_game(('f2f3', 'e7e5', 'g2g4', 'd8h4'), result='0-1')
        record, engine = self.run_review(game, [
            {'score': PovScore(Cp(0), chess.WHITE)}, {'score': PovScore(Mate(2), chess.BLACK)},
            {'score': PovScore(Cp(-20), chess.WHITE)}, {'score': PovScore(Mate(1), chess.BLACK)},
        ])
        self.assertEqual(sum(not call.kwargs for call in engine.analyse.call_args_list), 4)
        self.assertEqual(record.points['1'], {'kind': 'mate', 'side': 'opponent', 'distance': 2})
        self.assertEqual(record.points['4'], {'kind': 'terminal', 'side': 'opponent', 'reason': 'checkmate'})
        self.assertEqual(record.key_moves[-1]['san'], 'Qh4#')

    def test_missing_interior_evaluation_keeps_other_points(self):
        game = self.make_game(('e2e4', 'e7e5', 'g1f3', 'b8c6'))
        score = {'score': PovScore(Cp(24), chess.WHITE)}
        record, engine = self.run_review(game, [score, score, score, {}, score])
        self.assertEqual(record.status, 'retry')
        self.assertEqual(set(record.points), {'0', '1', '2', '4'})
        self.assertTrue(all(not call.kwargs for call in engine.analyse.call_args_list))

    def test_unverifiable_record_keeps_official_result_without_starting_engine(self):
        from .review import review_fingerprint

        game = self.make_game(('f2f3', 'e7e5', 'g2g4', 'd8h4'), result='0-1')
        game.current_fen = chess.STARTING_FEN
        game.save(update_fields=['current_fen'])
        record, attempt = queue_review(game, review_fingerprint(game))
        with patch('apps.chess.tasks.review_engine') as engine:
            analyse_game_review.run(record.pk, str(attempt))
        engine.start.assert_not_called()
        record.refresh_from_db()
        game.refresh_from_db()
        self.assertEqual(record.status, 'invalid')
        self.assertEqual(record.points, {})
        self.assertEqual(game.result, '0-1')
