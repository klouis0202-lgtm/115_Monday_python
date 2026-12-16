"""Durable Stockfish evaluations for challenge positions and submitted moves."""
import hashlib
import json
import logging
import math
import uuid
from datetime import timedelta
from time import monotonic

import chess
from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from .engine import EngineError, EngineManager
from .models import ChallengeAnalysis, Game
from .review import player_evaluation

logger = logging.getLogger(__name__)
review_engine = EngineManager(limit=1)
MAX_VARIATIONS = 3
MAX_LINE_PLIES = 8
MAX_BATCH_SIZE = 20
MAX_SEARCH_SECONDS = 5
RUN_SECONDS = 100
CLAIM_DURATION = timedelta(minutes=3)
RETRY_DELAY = timedelta(minutes=1)


def engine_configuration():
    return {
        "path": str(settings.STOCKFISH_PATH),
        "seconds": settings.STOCKFISH_REVIEW_SECONDS,
        "version": settings.STOCKFISH_REVIEW_VERSION,
        "format": 1,
    }


def analysis_key(history_fen, history_moves, engine_settings, move):
    identity = (history_fen, history_moves, engine_settings, move)
    return hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()


def find_analysis(history_fen, history_moves, engine_settings, *, move=""):
    key = analysis_key(history_fen, history_moves, engine_settings, move)
    return ChallengeAnalysis.objects.filter(key=key).first()


def request_analysis(history_fen, history_moves, engine_settings, *, move=""):
    key = analysis_key(history_fen, history_moves, engine_settings, move)
    record, _created = ChallengeAnalysis.objects.get_or_create(key=key, defaults={
        "history_fen": history_fen,
        "history_moves": history_moves,
        "engine_settings": engine_settings,
        "move": move,
    })
    return record


def terminal_evaluation(board, turn):
    outcome = board.outcome()
    if outcome is None:
        return None
    if outcome.winner is None:
        return {"kind": "cp", "cp": 0}
    return {"kind": "mate", "side": "player" if outcome.winner == turn else "opponent", "distance": 0}


def variation(board, info, expected_move):
    pv = info.get("pv")
    if not pv or (expected_move and pv[0] != expected_move):
        raise EngineError("challenge_missing_variation")
    line_board = board.copy()
    line = []
    for move in pv[:MAX_LINE_PLIES]:
        if move not in line_board.legal_moves:
            raise EngineError("challenge_invalid_variation")
        line.append(move.uci())
        line_board.push(move)
    first_move_board = board.copy()
    first_move_board.push(pv[0])
    color = Game.Color.WHITE if board.turn else Game.Color.BLACK
    evaluation = terminal_evaluation(first_move_board, board.turn) or player_evaluation(info.get("score"), color)
    if evaluation is None:
        raise EngineError("challenge_missing_exact_score")
    return {"move": line[0], "line": line, "evaluation": evaluation}


def search(record):
    board = chess.Board(record.history_fen)
    if not board.is_valid():
        raise ValueError("Invalid initial position")
    for move in record.history_moves:
        if not board.push_uci(move):
            raise ValueError("Unexpected null move")
    if board.is_game_over():
        raise ValueError("Challenge is already over")

    requested = board.parse_uci(record.move) if record.move else None
    if requested is not None:
        if not requested:
            raise ValueError("Unexpected null move")
        board.push(requested)
        try:
            evaluation = terminal_evaluation(board, not board.turn)
        finally:
            board.pop()
        if evaluation:
            return [{"move": record.move, "line": [record.move], "evaluation": evaluation}]

    path = settings.STOCKFISH_PATH
    seconds = record.engine_settings["seconds"]
    if (record.engine_settings["path"] != str(path) or record.engine_settings["format"] != 1
            or not isinstance(seconds, (int, float)) or not math.isfinite(seconds)
            or not 0 < seconds <= MAX_SEARCH_SECONDS):
        raise ValueError("Unsupported challenge engine settings")

    multipv = min(MAX_VARIATIONS, board.legal_moves.count())
    token = review_engine.start(path)
    try:
        if requested is None:
            lines = review_engine.analyse_exact(token, board, seconds, multipv=multipv)
        else:
            lines = [review_engine.analyse_exact(token, board, seconds, root_moves=[requested])]
        if not lines:
            raise EngineError("challenge_missing_variation")
        entries = [variation(board, lines[0], requested)]
        for line in lines[1:]:
            try:
                entries.append(variation(board, line, requested))
            except EngineError:
                # An unscored alternative can be analyzed on demand if a player chooses it.
                continue
        if len({entry["move"] for entry in entries}) != len(entries):
            raise EngineError("challenge_duplicate_variation")
        return entries
    finally:
        review_engine.stop(token)


def available_work(now):
    return ChallengeAnalysis.objects.filter(result__isnull=True).filter(
        Q(expires_at__isnull=True) | Q(expires_at__lte=now),
    )


def analyze_pending(limit=MAX_BATCH_SIZE):
    """Claim and evaluate a bounded batch. Expired workers cannot replace results."""
    deadline = monotonic() + RUN_SECONDS
    rows = list(available_work(timezone.now()).order_by("pk")[:max(0, min(limit, MAX_BATCH_SIZE))])
    completed = 0
    for record in rows:
        if monotonic() >= deadline:
            break
        attempt = uuid.uuid4()
        now = timezone.now()
        if not available_work(now).filter(pk=record.pk).update(
            attempt=attempt, expires_at=now + CLAIM_DURATION,
        ):
            continue
        owned = ChallengeAnalysis.objects.filter(pk=record.pk, attempt=attempt, result__isnull=True)
        try:
            result = search(record)
        except (EngineError, TimeoutError, ValueError, TypeError, KeyError) as exc:
            logger.info("Challenge evaluation %s deferred (%s)", record.pk, type(exc).__name__)
            owned.update(attempt=None, expires_at=timezone.now() + RETRY_DELAY)
        else:
            completed += owned.filter(expires_at__gt=timezone.now()).update(
                attempt=None, expires_at=None, result=result,
            )
    return completed
