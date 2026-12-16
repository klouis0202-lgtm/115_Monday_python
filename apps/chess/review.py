import hashlib
import json

import chess
from chess.engine import PovScore
from django.conf import settings

from .board import saved_board
from .models import Game


def is_review_eligible(game):
    return (
        settings.CHESS_GAME_REVIEW_ENABLED
        and game.status == Game.Status.FINISHED
        and game.mode in Game.Mode.values
    )


def reviews_both_sides(game):
    return game.mode in (Game.Mode.BOTH, Game.Mode.MANUAL)


def review_perspective(game):
    return Game.Color.WHITE if reviews_both_sides(game) else game.player_color


def review_fingerprint(game):
    identity = (
        game.history_fen, game.current_fen, game.moves, review_perspective(game), game.result,
        settings.STOCKFISH_PATH, settings.STOCKFISH_REVIEW_SECONDS, settings.STOCKFISH_REVIEW_VERSION,
    )
    if reviews_both_sides(game):
        identity += (game.mode,)
    return hashlib.sha256(json.dumps(identity, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def review_board(game):
    if not isinstance(game.moves, list) or not all(isinstance(move, str) for move in game.moves):
        raise ValueError('Invalid game history')
    board = saved_board(game)
    if not board.root().is_valid() or not board.is_valid() or any(not move for move in board.move_stack):
        raise ValueError('Invalid game history')
    return board


def replay_positions(board):
    """Yield each position in order, reusing the replay board and its move stack."""
    position = board.root()
    yield 0, position
    for index, move in enumerate(board.move_stack, start=1):
        position.push(move)
        yield index, position


def player_evaluation(score, player_color):
    if not isinstance(score, PovScore):
        return None
    player_score = score.pov(player_color == Game.Color.WHITE)
    mate = player_score.mate()
    if mate is None and player_score.score() is not None:
        return {'kind': 'cp', 'cp': player_score.score()}
    if mate:
        return {'kind': 'mate', 'side': 'player' if mate > 0 else 'opponent', 'distance': abs(mate)}
    return None
