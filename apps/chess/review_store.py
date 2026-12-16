import uuid
from datetime import timedelta

from django.db.models import Q
from django.db.models.functions import Now
from django.utils import timezone

from .models import GameReview
from .review import reviews_both_sides

QUEUE_LEASE = timedelta(minutes=10)
WORK_LEASE = timedelta(minutes=2)
BROKER_RETRY_DELAY = timedelta(seconds=30)
ACTIVE_STATUSES = (GameReview.Status.QUEUED, GameReview.Status.RUNNING)
EXPIRED_LEASE = Q(expires_at__lte=Now()) | Q(expires_at__isnull=True)


def get_review(game, fingerprint):
    return GameReview.objects.filter(game=game, fingerprint=fingerprint).first()


def queue_review(game, fingerprint):
    review, _ = GameReview.objects.get_or_create(game=game, fingerprint=fingerprint)
    attempt = uuid.uuid4()
    eligible = Q(status=GameReview.Status.RETRY) | (
        Q(status__in=ACTIVE_STATUSES) & EXPIRED_LEASE
    )
    if reviews_both_sides(game):
        eligible |= Q(status=GameReview.Status.COMPLETE, key_moves_complete=False)
    acquired = GameReview.objects.filter(eligible, pk=review.pk).update(
        status=GameReview.Status.QUEUED, attempt=attempt, expires_at=Now() + QUEUE_LEASE,
    )
    review.refresh_from_db()
    return review, attempt if acquired else None


def claim_review(review_id, attempt):
    claimed = GameReview.objects.filter(
        pk=review_id, status=GameReview.Status.QUEUED, attempt=attempt, expires_at__gt=Now(),
    ).update(status=GameReview.Status.RUNNING, expires_at=Now() + WORK_LEASE)
    if claimed:
        return running_attempt(review_id, attempt).first()
    return None


def running_attempt(review_id, attempt):
    return GameReview.objects.filter(
        pk=review_id, status=GameReview.Status.RUNNING, attempt=attempt, expires_at__gt=Now(),
    )


def save_review_progress(review_id, attempt, *, points, assessments):
    return bool(running_attempt(review_id, attempt).update(
        points=points, assessments=assessments, expires_at=Now() + WORK_LEASE,
    ))


def finish_review(review_id, attempt, status, *, key_moves=None):
    if status not in (GameReview.Status.COMPLETE, GameReview.Status.RETRY, GameReview.Status.INVALID):
        raise ValueError("Review can only finish as complete, retryable or invalid")
    changes = {"status": status, "attempt": None, "expires_at": None}
    if key_moves is not None:
        changes["key_moves"] = key_moves
        changes["key_moves_complete"] = status == GameReview.Status.COMPLETE
    return bool(running_attempt(review_id, attempt).update(**changes))


def fail_queue(review_id, attempt):
    return bool(GameReview.objects.filter(
        pk=review_id, status=GameReview.Status.QUEUED, attempt=attempt,
    ).update(status=GameReview.Status.RETRY, attempt=None, expires_at=Now() + BROKER_RETRY_DELAY))


def recoverable_reviews():
    return GameReview.objects.filter(
        (Q(status__in=ACTIVE_STATUSES) & EXPIRED_LEASE)
        | Q(status=GameReview.Status.RETRY, expires_at__lte=Now())
    )


def review_state(review, *, require_key_moves=False):
    if require_key_moves and review.status == GameReview.Status.COMPLETE and not review.key_moves_complete:
        return GameReview.Status.RETRY
    if review.status in ACTIVE_STATUSES and (review.expires_at is None or review.expires_at <= timezone.now()):
        return GameReview.Status.RETRY
    return review.status
