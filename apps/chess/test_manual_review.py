from types import SimpleNamespace
from unittest import TestCase

import chess

from .manual_review import ManualReview


class ManualReviewTest(TestCase):
    def analyze(self, moves, *, result, fen=chess.STARTING_FEN):
        board = chess.Board(fen)
        review = ManualReview()
        for ply, uci in enumerate(moves.split(), start=1):
            move = board.parse_uci(uci)
            notation = board.variation_san([move])
            review.record(board, move, notation, ply)
            board.push(move)
        return review.summary(SimpleNamespace(result=result), board)

    # spectra-scenario: chess-post-game-replay / The rules-based summary identifies recorded events / Fool's mate
    def test_fools_mate_identifies_the_winner_and_final_position(self):
        summary = self.analyze("f2f3 e7e5 g2g4 d8h4", result="0-1")
        self.assertEqual(
            summary,
            {
                "result": "0-1",
                "ending": "checkmate",
                "moves": {"white": 2, "black": 2},
                "material_difference": 0,
                "events": [{"ply": 4, "notation": "2...Qh4#", "side": "black", "kinds": ["checkmate"]}],
            },
        )

    # spectra-scenario: chess-post-game-replay / The rules-based summary identifies recorded events
    def test_capture_and_castling_are_indexed_by_resulting_ply(self):
        capture = self.analyze("e2e4 d7d5 e4d5", result="1/2-1/2")
        self.assertEqual(capture["material_difference"], 1)
        self.assertEqual(
            capture["events"],
            [{"ply": 3, "notation": "2. exd5", "side": "white", "kinds": ["capture"]}],
        )

        castling = self.analyze("e8c8", result="1/2-1/2", fen="r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 8")
        self.assertEqual(castling["moves"], {"white": 0, "black": 1})
        self.assertEqual(
            castling["events"],
            [{"ply": 1, "notation": "8...O-O-O", "side": "black", "kinds": ["castling"]}],
        )

    # spectra-scenario: chess-post-game-replay / The rules-based summary identifies recorded events
    def test_promotion_with_check_records_both_events_and_final_material(self):
        summary = self.analyze("a7a8q", result="1/2-1/2", fen="7k/P7/8/8/8/8/8/K7 w - - 0 1")
        self.assertEqual(summary["material_difference"], 9)
        self.assertEqual(
            summary["events"],
            [{"ply": 1, "notation": "1. a8=Q+", "side": "white", "kinds": ["check", "promotion"]}],
        )

    # spectra-scenario: chess-post-game-replay / The rules-based summary identifies recorded events
    def test_reports_only_verified_ending_reasons_and_preserves_recorded_result(self):
        claimed = self.analyze("g1f3 g8f6 f3g1 f6g8 " * 2, result="1/2-1/2")
        self.assertEqual(claimed["result"], "1/2-1/2")
        self.assertIsNone(claimed["ending"])

        fen = "7k/8/8/8/8/8/8/K7 w - - 0 1"
        automatic = self.analyze("", result="1/2-1/2", fen=fen)
        self.assertEqual(automatic["ending"], "insufficient_material")
        inconsistent = self.analyze("", result="0-1", fen=fen)
        self.assertEqual(inconsistent["result"], "0-1")
        self.assertIsNone(inconsistent["ending"])
