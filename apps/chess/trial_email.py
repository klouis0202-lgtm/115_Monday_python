"""Deliver reserved Oracle Trial emails through the configured Django mail backend."""

import logging
from datetime import timedelta
from zoneinfo import ZoneInfo

from django.contrib.sites.models import Site
from django.core.mail import EmailMessage
from django.db.models import Value
from django.db.models.functions import Coalesce
from django.urls import reverse
from django.utils import timezone

from apps.accounts.email_backend import ResendDeliveryError

from .challenge_sessions import QUESTION_COUNT
from .group_membership import group_players
from .models import ChallengeAnswer, GroupTrialEmail


logger = logging.getLogger(__name__)
TAIPEI = ZoneInfo("Asia/Taipei")
BATCH_SIZE = 25
RETRY_DELAY = timedelta(minutes=2)
# Resend retains idempotency keys for 24 hours. Allow a margin for transport and scheduling.
SAFE_RETRY_WINDOW = timedelta(hours=23)


def trial_public_url(view_name, args):
    domain = Site.objects.get_current().domain
    return f"https://{domain}{reverse(view_name, args=args)}"


def _challenge_message(job, now):
    trial = job.challenge
    if trial.group_id != job.group_id or trial.reveal_at is None or trial.reveal_at <= now:
        return None
    if not trial.invitees.filter(player_id=job.recipient_id).exists():
        return None

    if job.kind == GroupTrialEmail.Kind.REMINDER:
        answers = ChallengeAnswer.objects.filter(question__challenge=trial, player_id=job.recipient_id).count()
        if answers >= QUESTION_COUNT:
            return None
        subject = "ChessOracle｜神諭試煉作答提醒"
        lead = f"你在「{trial.name}」還有題目未作答。"
    else:
        if trial.host_id == job.recipient_id:
            return None
        subject = "ChessOracle｜多人神諭試煉邀請"
        lead = f"你受邀參加「{trial.name}」。"

    cutoff = timezone.localtime(trial.reveal_at, TAIPEI).strftime("%Y/%m/%d %H:%M")
    url = trial_public_url("chess:challenge-play", [trial.public_id])
    return subject, f"{lead}\n截止時間（台北）{cutoff}\n{url}\n\nChessOracle"


def _finish(job, *, sent=False):
    GroupTrialEmail.objects.filter(pk=job.pk, finished_at__isnull=True).update(
        finished_at=timezone.now(), sent=sent,
    )


def _deliver(job, now, weekly_message):
    if now - job.started_at >= SAFE_RETRY_WINDOW:
        logger.warning("Oracle Trial email %s expired before confirmed delivery", job.pk)
        _finish(job)
        return
    if not job.recipient.email or not group_players(job.group).filter(pk=job.recipient_id).exists():
        _finish(job)
        return
    if job.kind == GroupTrialEmail.Kind.WEEKLY:
        contents = weekly_message(job)
    else:
        contents = _challenge_message(job, now)
    if contents is None:
        _finish(job)
        return

    subject, body = contents
    message = EmailMessage(subject, body, to=[job.recipient.email])
    message.resend_idempotency_key = f"chessoracle-trial/{job.delivery_id}"
    try:
        if message.send():
            _finish(job, sent=True)
        else:
            logger.warning("Oracle Trial email %s was not accepted", job.pk)
    except (ResendDeliveryError, OSError):
        logger.warning("Oracle Trial email %s delivery will be retried", job.pk)


def deliver_trial_emails(*, weekly_message=None):
    """Reserve a bounded batch. Weekly jobs are only claimed when a renderer is supplied."""
    pending = GroupTrialEmail.objects.filter(finished_at__isnull=True)
    if weekly_message is None:
        pending = pending.exclude(kind=GroupTrialEmail.Kind.WEEKLY)
    ids = list(pending.filter(due_at__lte=timezone.now()).order_by("due_at", "pk").values_list("pk", flat=True)[:BATCH_SIZE])
    for job_id in ids:
        now = timezone.now()
        claimed = pending.filter(pk=job_id, due_at__lte=now).update(
            started_at=Coalesce("started_at", Value(now)), due_at=now + RETRY_DELAY,
        )
        if claimed:
            job = pending.select_related("group", "challenge", "recipient").filter(pk=job_id).first()
            if job:
                _deliver(job, now, weekly_message)
