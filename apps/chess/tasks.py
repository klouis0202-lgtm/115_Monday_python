import logging
from time import monotonic

from celery import shared_task
from django.conf import settings
from kombu.exceptions import OperationalError
from redis.exceptions import TimeoutError as RedisTimeout

from .engine import EngineError, EngineManager
from .models import Game, GameReview
from .review import (
    is_review_eligible, player_evaluation, replay_positions, review_board, review_fingerprint,
    review_perspective, reviews_both_sides,
)
from .review_moments import assess_key_moves, build_key_moves
from .review_store import claim_review, fail_queue, finish_review, queue_review, recoverable_reviews, save_review_progress

review_engine = EngineManager(limit=1)
logger = logging.getLogger(__name__)
REVIEW_RUN_SECONDS = 120


@shared_task(queue="chess-review", ignore_result=True, time_limit=120)
def process_chess_challenges():
    from django.core.cache import cache

    from .challenge_analysis import analyze_pending
    from .challenge_scoring import settle_group_trials, settle_pending_answers
    from .challenge_sessions import refresh_pool
    from .weekly_oracle import settle_trial_weeks

    lock = "chess:challenge:worker"
    if not cache.add(lock, True, timeout=150):
        return
    try:
        settle_pending_answers()
        settle_group_trials()
        settle_trial_weeks()
        refresh_pool()
        analyze_pending()
        settle_pending_answers()
        settle_group_trials()
        settle_trial_weeks()
    finally:
        cache.delete(lock)


@shared_task(queue="celery", ignore_result=True)
def process_trial_email():
    from .trial_email import deliver_trial_emails
    from .weekly_oracle import weekly_trial_message

    deliver_trial_emails(weekly_message=weekly_trial_message)


def dispatch_review(review_id, attempt):
    try:
        analyse_game_review.apply_async(args=(review_id, str(attempt)), retry=False)
    except (OperationalError, RedisTimeout, TimeoutError):
        logger.warning('Could not dispatch chess review %s', review_id)
        fail_queue(review_id, attempt)
        return False
    return True


@shared_task(queue='celery', ignore_result=True)
def recover_game_reviews():
    if not settings.CHESS_GAME_REVIEW_ENABLED:
        return

    pending = recoverable_reviews()
    for review in pending.select_related('game').order_by('expires_at', 'pk')[:20]:
        game = review.game
        if not is_review_eligible(game) or review_fingerprint(game) != review.fingerprint:
            pending.filter(pk=review.pk, attempt=review.attempt).update(
                status=GameReview.Status.RETRY, attempt=None, expires_at=None,
            )
            continue
        queued, attempt = queue_review(game, review.fingerprint)
        if attempt is not None:
            dispatch_review(queued.pk, attempt)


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
        if not is_review_eligible(game) or review_fingerprint(game) != record.fingerprint:
            return
        both_sides = reviews_both_sides(game)
        perspective = review_perspective(game)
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
            point = (terminal_evaluation(outcome, perspective) if index == end and outcome else
                     player_evaluation(search(position).get('score'), perspective))
            if point is not None:
                record.points[key] = point
                checkpoint()
        if len(record.points) == end + 1 and assess_key_moves(
            board, record.points, perspective, record.assessments, search, checkpoint, both_sides=both_sides,
        ):
            status = GameReview.Status.COMPLETE
    except EngineError as exc:
        logger.info('Chess review %s paused: %s', review_id, exc)
    finally:
        if token is not None:
            review_engine.stop(token)
        key_moves = None
        if board is not None:
            key_moves = build_key_moves(board, record.points, record.assessments, both_sides=both_sides)
        finish_review(review_id, attempt, status, key_moves=key_moves)
