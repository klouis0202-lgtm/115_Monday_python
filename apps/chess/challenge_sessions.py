"""Prepare shared question evidence and create immutable five-question sessions."""
from random import SystemRandom
from secrets import token_hex

from django.core.cache import cache
from django.db import transaction
from django.db.models import F, Q, Window
from django.db.models.functions import RowNumber

from .challenge_analysis import engine_configuration, request_analysis
from .challenge_pool import candidate_positions, finished_games
from .models import Challenge, ChallengeAnalysis, ChallengePoolPosition, ChallengeQuestion, Game, GameReview
from .review import review_fingerprint

QUESTION_COUNT = 5
SCORING_VERSION = "1"
POOL_BATCH = 2
POOL_QUEUE_LIMIT = 24
SELECTION_LIMIT = 100
CURSOR_KEY = "chess:challenge:pool-cursor"


def refresh_pool():
    """Scan a bounded slice of the global pool, continuing from the previous run."""
    configuration = engine_configuration()
    pending = ChallengeAnalysis.objects.filter(
        engine_settings=configuration, move="", result__isnull=True, expires_at__isnull=True,
    ).count()
    if pending >= POOL_QUEUE_LIMIT:
        return
    games = list(finished_games(after_id=cache.get(CURSOR_KEY, 0), limit=POOL_BATCH))
    if not games:
        cache.delete(CURSOR_KEY)
        return
    for game in games:
        review = GameReview.objects.filter(
            game=game, fingerprint=review_fingerprint(game), status=GameReview.Status.COMPLETE,
        ).first()
        for snapshot in candidate_positions(game, review):
            analysis = request_analysis(snapshot["history_fen"], snapshot["history_moves"], configuration)
            ChallengePoolPosition.objects.get_or_create(
                source=game, analysis=analysis, defaults={"position_key": snapshot["position_key"]},
            )
    cache.set(CURSOR_KEY, games[-1].pk, timeout=None)


def ready_positions(configuration):
    positions = ChallengePoolPosition.objects.filter(
        source__status=Game.Status.FINISHED, analysis__engine_settings=configuration,
        analysis__result__isnull=False,
    ).filter(
        Q(analysis__result__0__evaluation__kind="cp") | Q(analysis__result__0__evaluation__side="player"),
    )
    distinct = positions.annotate(
        position_rank=Window(RowNumber(), partition_by=[F("position_key")], order_by=F("pk").desc()),
    ).filter(position_rank=1).select_related("analysis").order_by("position_key")
    # Start at a random indexed position and wrap, so older games remain selectable.
    start = token_hex(32)
    selected = list(distinct.filter(position_key__gte=start)[:SELECTION_LIMIT])
    if len(selected) < SELECTION_LIMIT:
        selected.extend(distinct.filter(position_key__lt=start)[:SELECTION_LIMIT - len(selected)])
    return selected


@transaction.atomic
def open_challenge(host, *, group=None, room=None, name="", reveal_at=None):
    configuration = engine_configuration()
    ready = ready_positions(configuration)
    if len(ready) < QUESTION_COUNT:
        return None
    challenge = Challenge.objects.create(
        host=host, group=group, room=room, name=name, reveal_at=reveal_at,
        scoring_version=SCORING_VERSION, engine_settings=configuration,
    )
    questions = [
        ChallengeQuestion(
            challenge=challenge, number=number, position_key=position.position_key,
            history_fen=position.analysis.history_fen, history_moves=position.analysis.history_moves,
            solution=position.analysis.result,
        )
        for number, position in enumerate(SystemRandom().sample(ready, QUESTION_COUNT), start=1)
    ]
    ChallengeQuestion.objects.bulk_create(questions)
    return challenge
