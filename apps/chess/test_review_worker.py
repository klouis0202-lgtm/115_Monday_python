from datetime import timedelta
from unittest.mock import patch

import chess
from chess.engine import Cp, Mate, PovScore
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from kombu.exceptions import OperationalError

from .engine import EngineError
from .models import Game, GameReview, Room
from .review import review_fingerprint
from .review_store import queue_review
from . import tasks
from .tasks import analyse_game_review
from .test_review import recorded_game


class ReviewWorkerTest(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username='review-worker')
        self.room = Room.objects.create(owner=user, name='Review', code='review-worker')

    def make_game(self, moves, *, mode=Game.Mode.COMPUTER, **kwargs):
        return Game.objects.create(room=self.room, mode=mode, status='finished',
                                   **vars(recorded_game(moves, **kwargs)))

    @patch('apps.chess.tasks.analyse_game_review.apply_async')
    def test_recovers_interrupted_review_without_replacing_saved_points(self, publish):
        game = self.make_game(('f2f3', 'e7e5', 'g2g4', 'd8h4'), result='0-1')
        record, first_attempt = queue_review(game, review_fingerprint(game))
        points = {'0': {'kind': 'cp', 'cp': 25}}
        GameReview.objects.filter(pk=record.pk).update(
            status=GameReview.Status.RUNNING, points=points, expires_at=timezone.now() - timedelta(seconds=1),
        )
        tasks.recover_game_reviews.run()
        tasks.recover_game_reviews.run()
        record.refresh_from_db()
        self.assertEqual(record.status, GameReview.Status.QUEUED)
        self.assertNotEqual(record.attempt, first_attempt)
        self.assertEqual(record.points, points)
        publish.assert_called_once_with(args=(record.pk, str(record.attempt)), retry=False)

    @patch('apps.chess.tasks.analyse_game_review.apply_async')
    def test_recovers_after_broker_failure(self, publish):
        game = self.make_game(('f2f3', 'e7e5', 'g2g4', 'd8h4'), result='0-1')
        record, attempt = queue_review(game, review_fingerprint(game))
        publish.side_effect = OperationalError('not connected')
        self.assertFalse(tasks.dispatch_review(record.pk, attempt))
        record.refresh_from_db()
        self.assertEqual(record.status, GameReview.Status.RETRY)
        self.assertGreater(record.expires_at, timezone.now())
        tasks.recover_game_reviews.run()
        publish.assert_called_once()

        publish.side_effect = None
        GameReview.objects.filter(pk=record.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        tasks.recover_game_reviews.run()
        record.refresh_from_db()
        self.assertEqual(record.status, GameReview.Status.QUEUED)
        self.assertEqual(publish.call_count, 2)

    def run_review(self, game, engine_output):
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

    def test_control_both_sides_resume_keeps_white_scores_and_recorded_draw_positions(self):
        moves = ('e2e4', 'e7e5') + ('g1f3', 'g8f6', 'f3g1', 'f6g8') * 2
        game = self.make_game(moves, mode=Game.Mode.BOTH, player_color='black')
        even = {'score': PovScore(Cp(0), chess.WHITE)}
        edge = {'score': PovScore(Cp(120), chess.WHITE)}
        record, _ = self.run_review(game, [even] + [edge] * 9 + [EngineError('engine_exited')])
        self.assertEqual(record.status, 'retry')
        self.assertEqual(record.points['0'], {'kind': 'cp', 'cp': 0})
        self.assertEqual(record.points['1'], {'kind': 'cp', 'cp': 120})
        self.assertEqual(set(record.points), {str(index) for index in range(10)})

        def check_search_position(_token, position, _seconds, *, root_moves=None):
            if root_moves is not None:
                return {'score': PovScore(Cp(0), chess.WHITE), 'pv': [root_moves[0]]}
            self.assertEqual(tuple(move.uci() for move in position.move_stack), moves)
            self.assertTrue(position.can_claim_threefold_repetition())
            return {'score': PovScore(Cp(-30), chess.WHITE)}

        _, attempt = queue_review(game, review_fingerprint(game))
        with patch('apps.chess.tasks.review_engine') as engine:
            engine.renew.return_value = True
            engine.analyse.side_effect = check_search_position
            analyse_game_review.run(record.pk, str(attempt))
            self.assertEqual(sum(not call.kwargs for call in engine.analyse.call_args_list), 1)
            self.assertTrue(any(call.kwargs for call in engine.analyse.call_args_list))
        record.refresh_from_db()
        self.assertEqual(record.status, 'complete')
        self.assertEqual(set(record.points), {str(index) for index in range(11)})
        self.assertEqual(record.points['10'], {'kind': 'cp', 'cp': -30})
        self.assertEqual(record.key_moves, [])
        self.assertEqual(game.result, '1/2-1/2')

    def test_control_both_sides_mate_prediction_and_final_result_use_white_perspective(self):
        game = self.make_game(('f2f3', 'e7e5', 'g2g4', 'd8h4'), mode=Game.Mode.BOTH,
                              player_color='black', result='0-1')
        record, engine = self.run_review(game, [
            {'score': PovScore(Cp(0), chess.WHITE)}, {'score': PovScore(Mate(2), chess.BLACK)},
            {'score': PovScore(Cp(120), chess.WHITE)}, {'score': PovScore(Mate(1), chess.BLACK)},
        ])
        self.assertEqual(sum(not call.kwargs for call in engine.analyse.call_args_list), 4)
        self.assertEqual(record.status, 'complete')
        self.assertEqual(record.points['1'], {'kind': 'mate', 'side': 'opponent', 'distance': 2})
        self.assertEqual(record.points['2'], {'kind': 'cp', 'cp': 120})
        self.assertEqual(record.points['4'], {'kind': 'terminal', 'side': 'opponent', 'reason': 'checkmate'})
        entry, = record.key_moves
        self.assertEqual((entry['index'], entry['side'], entry['san'], entry['kind']),
                         (4, 'black', 'Qh4#', 'checkmate'))

    def test_control_both_sides_marks_the_move_that_causes_stalemate(self):
        game = self.make_game(('g6f5',), mode=Game.Mode.BOTH, initial_fen='7k/5K2/6Q1/8/8/8/8/8 w - - 0 1')
        record, engine = self.run_review(game, [{'score': PovScore(Mate(1), chess.WHITE)}])
        self.assertEqual(engine.analyse.call_count, 1)
        self.assertEqual(record.status, 'complete')
        self.assertEqual(record.points['1'], {'kind': 'terminal', 'side': 'draw', 'reason': 'stalemate'})
        entry, = record.key_moves
        self.assertEqual((entry['index'], entry['side'], entry['san'], entry['kind']), (1, 'white', 'Qf5', 'draw'))

    # spectra-scenario: post-game-computer-review / A finished manual game receives Stockfish analysis
    def test_manual_review_scores_white_and_assesses_both_sides(self):
        game = self.make_game(('e2e4', 'e7e5'), mode=Game.Mode.MANUAL, player_color='black')
        record, attempt = queue_review(game, review_fingerprint(game))
        timeline = {0: 0, 1: -240, 2: 240}

        def search(_token, position, _seconds, *, root_moves=None):
            index = len(position.move_stack)
            if root_moves is None:
                return {'score': PovScore(Cp(timeline[index]), chess.WHITE)}
            actual_move = chess.Move.from_uci(game.moves[index])
            score = timeline[index + 1] if root_moves == [actual_move] else 0
            return {'score': PovScore(Cp(score), chess.WHITE), 'pv': [root_moves[0]]}

        with patch('apps.chess.tasks.review_engine') as engine:
            engine.renew.return_value = True
            engine.analyse.side_effect = search
            analyse_game_review.run(record.pk, str(attempt))
            engine.start.assert_called_once()
            engine.stop.assert_called_once()
        record.refresh_from_db()
        self.assertEqual(record.status, GameReview.Status.COMPLETE)
        self.assertTrue(record.key_moves_complete)
        self.assertEqual(record.points, {str(index): {'kind': 'cp', 'cp': cp} for index, cp in timeline.items()})
        self.assertEqual(
            [(move['index'], move['side'], move['kind']) for move in record.key_moves],
            [(1, 'white', 'blunder'), (2, 'black', 'blunder')],
        )

    def test_control_both_sides_retry_keeps_finished_move_comparisons(self):
        game = self.make_game(('e2e4', 'e7e5'), mode=Game.Mode.BOTH)
        even = {'kind': 'cp', 'cp': 0}
        points = dict.fromkeys(('0', '1', '2'), even)
        record, attempt = queue_review(game, review_fingerprint(game))
        GameReview.objects.filter(pk=record.pk).update(points=points)

        def search(_token, position, _seconds, *, root_moves):
            if position.turn == chess.BLACK:
                raise EngineError('engine_exited')
            actual = root_moves == [chess.Move.from_uci('e2e4')]
            return {'score': PovScore(Cp(0 if actual else -260), chess.WHITE), 'pv': [root_moves[0]]}

        with patch('apps.chess.tasks.review_engine') as engine:
            engine.analyse.side_effect = search
            analyse_game_review.run(record.pk, str(attempt))
        record.refresh_from_db()
        self.assertEqual(record.status, 'retry')
        self.assertEqual(record.points, points)
        self.assertEqual([(move['index'], move['kind']) for move in record.key_moves], [(1, 'defense')])

        record, engine = self.run_review(game, [])
        self.assertEqual(record.status, 'complete')
        played, alternatives = [call.kwargs['root_moves'] for call in engine.analyse.call_args_list]
        self.assertEqual(played, [chess.Move.from_uci('e7e5')])
        self.assertIn(chess.Move.from_uci('a7a6'), alternatives)
        self.assertNotIn(played[0], alternatives)
        self.assertEqual([(move['index'], move['kind']) for move in record.key_moves], [(1, 'defense')])

    def test_missing_interior_evaluation_keeps_other_points(self):
        game = self.make_game(('e2e4', 'e7e5', 'g1f3', 'b8c6'))
        score = {'score': PovScore(Cp(24), chess.WHITE)}
        record, engine = self.run_review(game, [score, score, score, {}, score])
        self.assertEqual(record.status, 'retry')
        self.assertEqual(set(record.points), {'0', '1', '2', '4'})
        self.assertTrue(all(not call.kwargs for call in engine.analyse.call_args_list))

    def test_unverifiable_record_keeps_official_result_without_starting_engine(self):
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
