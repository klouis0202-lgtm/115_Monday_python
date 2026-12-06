import logging
from time import monotonic

from celery import shared_task
from django.conf import settings

from .engine import EngineError, EngineManager
from .models import Game, GameReview
from .review import player_evaluation, replay_positions, review_board, review_fingerprint
from .review_moments import assess_key_moves, build_key_moves
from .review_store import claim_review, finish_review, save_review_progress

review_engine = EngineManager(limit=1)
logger = logging.getLogger(__name__)
REVIEW_RUN_SECONDS = 120


def terminal_evaluation(outcome, player_color):
    if outcome.winner is None:
        side = 'draw'
    else:
        side = 'player' if outcome.winner == (player_color == Game.Color.WHITE) else 'opponent'
    return {'kind': 'terminal', 'side': side, 'reason': outcome.termination.name.lower()}


@shared_task(queue='chess-review', ignore_result=True, time_limit=150)
def analyse_game_review(review_id, attempt):
    record = claim_review(review_id, attempt)
    if record is None:
        return

    status = GameReview.Status.RETRY
    token = None
    board = None
    deadline = monotonic() + REVIEW_RUN_SECONDS
    try:
        game = record.game
        if (not settings.CHESS_GAME_REVIEW_ENABLED or game.mode != Game.Mode.COMPUTER
                or game.status != Game.Status.FINISHED or review_fingerprint(game) != record.fingerprint):
            return
        try:
            board = review_board(game)
            outcome = board.outcome()
            if game.result != (outcome.result() if outcome else Game.Result.DRAW):
                raise ValueError('Result mismatch')
        except (TypeError, ValueError):
            board = None
            status = GameReview.Status.INVALID
            return

        def search(position, *, root_moves=None):
            nonlocal token
            if monotonic() >= deadline:
                raise EngineError('review_time_budget')
            if token is None:
                token = review_engine.start(settings.STOCKFISH_PATH)
            if not review_engine.renew(token):
                raise EngineError('invalid_lease')
            options = {} if root_moves is None else {'root_moves': root_moves}
            return review_engine.analyse(token, position, settings.STOCKFISH_REVIEW_SECONDS, **options)

        def checkpoint():
            if not save_review_progress(review_id, attempt, points=record.points, assessments=record.assessments):
                raise EngineError('review_attempt_expired')

        end = len(board.move_stack)
        for index, position in replay_positions(board):
            key = str(index)
            if key in record.points:
                continue
            point = (terminal_evaluation(outcome, game.player_color) if index == end and outcome else
                     player_evaluation(search(position).get('score'), game.player_color))
            if point is not None:
                record.points[key] = point
                checkpoint()
        if len(record.points) == end + 1:
            assessed = assess_key_moves(board, record.points, game.player_color, record.assessments, search, checkpoint)
            if assessed:
                status = GameReview.Status.COMPLETE
    except EngineError as exc:
        logger.info('Chess review %s paused: %s', review_id, exc)
    finally:
        if token is not None:
            review_engine.stop(token)
        key_moves = build_key_moves(board, record.points, record.assessments) if board is not None else None
        finish_review(review_id, attempt, status, key_moves=key_moves)
