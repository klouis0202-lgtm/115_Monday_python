"""Summarize a recorded game from its replay without consulting an engine."""

import chess


_MATERIAL_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
}


class ManualReview:
    def __init__(self):
        self._moves = {"white": 0, "black": 0}
        self._events = []

    def record(self, position, move, notation, ply):
        """Collect events before the replay advances to the resulting ply."""
        side = "white" if position.turn == chess.WHITE else "black"
        self._moves[side] += 1

        kinds = []
        if position.is_capture(move):
            kinds.append("capture")
        if notation.endswith("#"):
            kinds.append("checkmate")
        elif notation.endswith("+"):
            kinds.append("check")
        if position.is_castling(move):
            kinds.append("castling")
        if move.promotion:
            kinds.append("promotion")

        if kinds:
            self._events.append({"ply": ply, "notation": notation, "side": side, "kinds": kinds})

    def summary(self, game, final_board):
        # A claimable draw alone does not prove why a recorded game ended.
        outcome = final_board.outcome(claim_draw=False)
        ending = outcome.termination.name.lower() if outcome and outcome.result() == game.result else None
        material_difference = sum(
            value * (len(final_board.pieces(piece, chess.WHITE)) - len(final_board.pieces(piece, chess.BLACK)))
            for piece, value in _MATERIAL_VALUES.items()
        )
        return {
            "result": game.result,
            "ending": ending,
            "moves": self._moves.copy(),
            "material_difference": material_difference,
            "events": self._events.copy(),
        }
