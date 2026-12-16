from datetime import timedelta
from unittest.mock import patch

import chess
from chess.engine import Cp, PovScore
from django.test import TestCase, override_settings
from django.utils import timezone

from .engine import EngineManager
from .models import STARTING_FEN


@override_settings(STOCKFISH_PATH="stockfish-test", STOCKFISH_REVIEW_SECONDS=0.2,
                   STOCKFISH_REVIEW_VERSION="test-1")
class ChallengeAnalysisTest(TestCase):
    @property
    def service(self):
        from . import challenge_analysis

        return challenge_analysis

    def request(self, moves=None, move="", configuration=None):
        return self.service.request_analysis(
            STARTING_FEN, moves or [], configuration or self.service.engine_configuration(), move=move,
        )

    # spectra-scenario: blind-chess-challenges / Both players choose the same move for the same position
    def test_pending_duplicate_claim_and_cache_hit_share_one_search(self):
        first = self.request(["e2e4"], move="e7e5")
        self.assertEqual(self.request(["e2e4"], move="e7e5").pk, first.pk)

        def search(*args, **kwargs):
            self.assertEqual(self.service.analyze_pending(), 0)
            return {"score": PovScore(Cp(37), chess.WHITE), "pv": [chess.Move.from_uci("e7e5")]}

        with patch.object(self.service, "review_engine") as engine:
            engine.analyse_exact.side_effect = search
            self.assertEqual(self.service.analyze_pending(), 1)
            self.assertEqual(self.service.analyze_pending(), 0)
            engine.analyse_exact.assert_called_once()
            self.assertEqual(engine.analyse_exact.call_args.kwargs["root_moves"], [chess.Move.from_uci("e7e5")])
        self.assertEqual(self.request(["e2e4"], move="e7e5").result, [{
            "move": "e7e5", "line": ["e7e5"], "evaluation": {"kind": "cp", "cp": -37},
        }])

    def test_versions_search_kinds_and_histories_have_separate_keys(self):
        config = self.service.engine_configuration()
        self.assertIsNone(self.service.find_analysis(STARTING_FEN, [], config))
        first = self.request()
        self.assertEqual(self.service.find_analysis(STARTING_FEN, [], config).pk, first.pk)
        self.assertEqual(len({
            first.pk, self.request(move="e2e4").pk,
            self.request(["g1f3", "g8f6", "f3g1", "f6g8"]).pk,
            self.request(configuration={**config, "version": "test-2"}).pk,
        }), 4)

    def test_timeout_leaves_durable_pending_job_then_retries(self):
        record = self.request(move="e2e4")
        with patch.object(self.service, "review_engine") as engine:
            engine.analyse_exact.side_effect = TimeoutError
            self.assertEqual(self.service.analyze_pending(limit=1), 0)
            engine.stop.assert_called_once()
        record.refresh_from_db()
        self.assertIsNone(record.result)
        self.assertIsNone(record.attempt)
        self.assertGreater(record.expires_at, timezone.now())
        self.assertEqual(self.service.analyze_pending(), 0)
        type(record).objects.filter(pk=record.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        with patch.object(self.service, "review_engine") as engine:
            engine.analyse_exact.return_value = {
                "score": PovScore(Cp(23), chess.WHITE), "pv": [chess.Move.from_uci("e2e4")],
            }
            self.assertEqual(self.service.analyze_pending(limit=1), 1)
        record.refresh_from_db()
        self.assertEqual(record.result[0]["evaluation"], {"kind": "cp", "cp": 23})

    def test_baseline_saves_only_legal_complete_variations(self):
        record = self.request()
        with patch.object(self.service, "review_engine") as engine:
            engine.analyse_exact.return_value = [
                {"score": PovScore(Cp(cp), chess.WHITE), "pv": [chess.Move.from_uci(move)]}
                for cp, move in ((35, "e2e4"), (23, "d2d4"), (20, "g1f3"))
            ]
            self.assertEqual(self.service.analyze_pending(), 1)
            self.assertEqual(engine.analyse_exact.call_args.kwargs["multipv"], 3)
        record.refresh_from_db()
        self.assertEqual([entry["move"] for entry in record.result], ["e2e4", "d2d4", "g1f3"])

    def test_missing_or_duplicate_search_evidence_is_retried(self):
        record = self.request()
        with patch.object(self.service, "review_engine") as engine:
            good = {"score": PovScore(Cp(38), chess.WHITE), "pv": [chess.Move.from_uci("e2e4")]}
            for response in ([], [good, good, good]):
                type(record).objects.filter(pk=record.pk).update(expires_at=None)
                engine.analyse_exact.return_value = response
                self.assertEqual(self.service.analyze_pending(), 0)
                record.refresh_from_db()
                self.assertIsNone(record.result)

    def test_last_exact_depth_survives_a_later_bound(self):
        manager = EngineManager(limit=1)
        best = {"score": PovScore(Cp(38), chess.WHITE), "pv": [chess.Move.from_uci("e2e4")],
                "depth": 10, "multipv": 1}
        other = {"score": PovScore(Cp(21), chess.WHITE), "pv": [chess.Move.from_uci("d2d4")],
                 "depth": 10, "multipv": 2}
        with patch("apps.chess.engine.chess.engine.SimpleEngine") as simple_engine:
            engine = simple_engine.popen_uci.return_value
            engine.analysis.return_value.__enter__.return_value = iter([
                best, other, dict(best, score=PovScore(Cp(15), chess.WHITE), depth=11, upperbound=True),
            ])
            token = manager.start("stockfish-test")
            try:
                self.assertEqual(manager.analyse_exact(token, chess.Board(), 0.2, multipv=2), [best, other])
            finally:
                manager.stop(token)

    def test_replaced_claim_cannot_overwrite_newer_worker(self):
        record = self.request(move="e2e4")
        winner = [{"move": "e2e4", "line": ["e2e4"], "evaluation": {"kind": "cp", "cp": 42}}]

        def search(*args, **kwargs):
            type(record).objects.filter(pk=record.pk).update(result=winner, attempt=None, expires_at=None)
            return {"score": PovScore(Cp(23), chess.WHITE), "pv": [chess.Move.from_uci("e2e4")]}

        with patch.object(self.service, "review_engine") as engine:
            engine.analyse_exact.side_effect = search
            self.assertEqual(self.service.analyze_pending(), 0)
        record.refresh_from_db()
        self.assertEqual(record.result, winner)

    # spectra-scenario: blind-chess-challenges / Near-best and forced-mate answers are graded appropriately
    def test_terminal_answer_records_mate_without_searching(self):
        record = self.request(["f2f3", "e7e5", "g2g4"], move="d8h4")
        with patch.object(self.service, "review_engine") as engine:
            self.assertEqual(self.service.analyze_pending(), 1)
            engine.start.assert_not_called()
        record.refresh_from_db()
        self.assertEqual(record.result, [{
            "move": "d8h4", "line": ["d8h4"], "evaluation": {"kind": "mate", "side": "player", "distance": 0},
        }])
