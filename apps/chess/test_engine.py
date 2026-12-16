from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import MagicMock, patch

import chess
import chess.engine
from django.test import SimpleTestCase
from .engine import EngineManager, EngineError

class EngineManagerTest(SimpleTestCase):
    def test_failure_does_not_report_ready(self):
        manager = EngineManager(limit=1, lease_seconds=1)
        with patch('chess.engine.SimpleEngine.popen_uci', side_effect=FileNotFoundError):
            with self.assertRaises(EngineError):
                manager.start('missing')
        self.assertEqual(len(manager.engines), 0)

    def test_start_renew_and_stop(self):
        from unittest.mock import MagicMock
        engine = MagicMock()
        manager = EngineManager(limit=1, lease_seconds=30)
        with patch('chess.engine.SimpleEngine.popen_uci', return_value=engine):
            token = manager.start('stockfish')
        self.assertTrue(manager.renew(token))
        self.assertTrue(manager.stop(token))
        engine.close.assert_called_once()
        self.assertFalse(manager.renew(token))
        manager.close_all()

    # spectra-scenario: two-sided-chess-play / Page disappears
    def test_expired_lease_closes_engine(self):
        from unittest.mock import MagicMock
        engine = MagicMock()
        manager = EngineManager(limit=1, lease_seconds=1)
        with patch('chess.engine.SimpleEngine.popen_uci', return_value=engine), patch('apps.chess.engine.time.monotonic', return_value=10):
            token = manager.start('stockfish')
        with patch('apps.chess.engine.time.monotonic', return_value=12):
            self.assertFalse(manager.renew(token))
        engine.close.assert_called_once()
        manager.close_all()

    def test_capacity_limit(self):
        from unittest.mock import MagicMock
        manager = EngineManager(limit=1, lease_seconds=30)
        with patch('chess.engine.SimpleEngine.popen_uci', return_value=MagicMock()):
            manager.start('stockfish')
            with self.assertRaises(EngineError):
                manager.start('stockfish')
        manager.close_all()

    def test_timeout_cleans_up_failed_engine(self):
        from unittest.mock import MagicMock
        engine = MagicMock()
        engine.ping.side_effect = TimeoutError()
        manager = EngineManager()
        with patch('chess.engine.SimpleEngine.popen_uci', return_value=engine):
            with self.assertRaises(EngineError):
                manager.start('stockfish')
        engine.close.assert_called_once()
        self.assertEqual(manager.engines, {})


class EngineAnalysisTest(SimpleTestCase):
    def setUp(self):
        self.manager = EngineManager()
        self.addCleanup(self.manager.close_all)
        self.board = chess.Board()

    def start(self, engine):
        with patch('chess.engine.SimpleEngine.popen_uci', return_value=engine):
            return self.manager.start('stockfish')

    def test_search_uses_lease_board_and_time_limit(self):
        engine = MagicMock()
        token = self.start(engine)
        self.assertIs(self.manager.analyse(token, self.board, 1), engine.analyse.return_value)
        engine.analyse.assert_called_once_with(
            self.board, chess.engine.Limit(time=1), info=chess.engine.INFO_SCORE | chess.engine.INFO_PV,
        )

    # spectra-scenario: stockfish-position-analysis / Analyze after a move
    def test_multipv_uses_one_search_with_the_existing_time_limit(self):
        engine = MagicMock()
        token = self.start(engine)
        self.assertIs(self.manager.analyse(token, self.board, 1, multipv=3), engine.analyse.return_value)
        engine.analyse.assert_called_once_with(
            self.board, chess.engine.Limit(time=1), info=chess.engine.INFO_SCORE | chess.engine.INFO_PV, multipv=3,
        )

    def test_timeout_and_exit_retire_the_lease(self):
        for failure, error in (
            (TimeoutError, 'analysis_timeout'),
            (chess.engine.EngineTerminatedError, 'engine_exited'),
        ):
            with self.subTest(failure=failure):
                engine = MagicMock()
                engine.analyse.side_effect = failure
                token = self.start(engine)
                with self.assertRaisesMessage(EngineError, error):
                    self.manager.analyse(token, self.board, 1)
                self.assertFalse(self.manager.renew(token))
                engine.close.assert_called_once()

    def test_expired_lease_does_not_search(self):
        engine = MagicMock()
        with patch('apps.chess.engine.time.monotonic', return_value=10):
            token = self.start(engine)
        with patch('apps.chess.engine.time.monotonic', return_value=56):
            with self.assertRaisesMessage(EngineError, 'invalid_lease'):
                self.manager.analyse(token, self.board, 1)
        engine.analyse.assert_not_called()
        engine.close.assert_called_once()

    def test_parallel_leases_and_stop_during_search(self):
        entered, release = Event(), Event()
        first, second = MagicMock(), MagicMock()
        def slow_search(*args, **kwargs):
            entered.set()
            return release.wait(timeout=3)

        first.analyse.side_effect = slow_search
        first_token, second_token = self.start(first), self.start(second)
        with ThreadPoolExecutor(max_workers=2) as executor:
            running = executor.submit(self.manager.analyse, first_token, self.board, 1)
            try:
                self.assertTrue(entered.wait(timeout=1))
                with self.assertRaisesMessage(EngineError, 'analysis_busy'):
                    self.manager.analyse(first_token, self.board, 1)
                self.assertTrue(self.manager.renew(first_token))
                concurrent = executor.submit(self.manager.analyse, second_token, self.board, 1)
                self.assertIs(concurrent.result(timeout=1), second.analyse.return_value)
                self.assertTrue(self.manager.stop(first_token))
            finally:
                release.set()
            with self.assertRaisesMessage(EngineError, 'invalid_lease'):
                running.result(timeout=1)
        first.close.assert_called_once()

    def computer_engine(self):
        engine = MagicMock()
        engine.options = {
            'Skill Level': chess.engine.Option('Skill Level', 'spin', 24, 3, 24, None),
            'UCI_LimitStrength': chess.engine.Option('UCI_LimitStrength', 'check', True, None, None, None),
        }
        return engine

    def test_play_maps_strength_and_returns_stockfish_move(self):
        engine = self.computer_engine()
        token = self.start(engine)
        move = chess.Move.from_uci('e2e4')
        engine.play.return_value = chess.engine.PlayResult(move, None)

        for strength, expected in (('beginner', 3), ('intermediate', 13), ('maximum', 24)):
            with self.subTest(strength=strength):
                returned = self.manager.play(token, self.board, 1, strength)
                self.assertIs(returned, move)
                engine.play.assert_called_with(
                    self.board, chess.engine.Limit(time=1),
                    options={'Skill Level': expected, 'UCI_LimitStrength': False},
                )

    def test_play_rejects_unsupported_strength_without_search(self):
        engine = self.computer_engine()
        token = self.start(engine)
        with self.assertRaisesMessage(EngineError, 'strength_unavailable'):
            self.manager.play(token, self.board, 1, 'invalid')
        del engine.options['Skill Level']
        with self.assertRaisesMessage(EngineError, 'strength_unavailable'):
            self.manager.play(token, self.board, 1, 'beginner')
        engine.play.assert_not_called()

    def test_play_errors_retire_failed_lease(self):
        for failure, error in (
            (TimeoutError, 'analysis_timeout'),
            (chess.engine.EngineTerminatedError, 'engine_exited'),
            (chess.engine.EngineError, 'analysis_failed'),
        ):
            with self.subTest(failure=failure):
                engine = self.computer_engine()
                engine.play.side_effect = failure
                token = self.start(engine)
                with self.assertRaisesMessage(EngineError, error):
                    self.manager.play(token, self.board, 1, 'beginner')
                self.assertFalse(self.manager.renew(token))
                engine.close.assert_called_once()

    def test_play_does_not_search_with_an_expired_lease(self):
        engine = self.computer_engine()
        with patch('apps.chess.engine.time.monotonic', return_value=10):
            token = self.start(engine)
        with patch('apps.chess.engine.time.monotonic', return_value=56):
            with self.assertRaisesMessage(EngineError, 'invalid_lease'):
                self.manager.play(token, self.board, 1, 'beginner')
        engine.play.assert_not_called()
        engine.close.assert_called_once()
