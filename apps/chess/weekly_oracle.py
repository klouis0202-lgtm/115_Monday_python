from datetime import datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone

from .group_membership import group_players
from .models import Challenge, GroupTrialEmail, RoomGroup, WeeklyOracleBoard


TAIPEI = ZoneInfo("Asia/Taipei")
WEEK = timedelta(days=7)
FINALIZATION_BATCH = 25


def week_start(moment):
    day = timezone.localdate(moment, timezone=TAIPEI)
    return day - timedelta(days=(day.weekday() + 1) % 7)


def track_trial_week(group, cutoff):
    board, _ = WeeklyOracleBoard.objects.get_or_create(group=group, starts_on=week_start(cutoff))
    return board


def week_trials(group, starts_on):
    start = datetime.combine(starts_on, time.min, tzinfo=TAIPEI)
    return Challenge.objects.filter(
        group=group, reveal_at__gte=start, reveal_at__lt=start + WEEK,
        invitation_key__isnull=False, scoring_version="2",
    )


def weekly_standings(trials):
    players = {}
    for result in trials:
        for entry in result:
            player_id = entry["player_id"]
            row = players.setdefault(player_id, {
                "player_id": player_id, "name": entry["name"], "total": 0, "count": 0,
            })
            row["name"] = entry["name"]
            row["total"] += entry["total"]
            row["count"] += 1
    ranked = sorted(
        ((Fraction(row["total"], row["count"]), row) for row in players.values()),
        key=lambda item: (-item[0], item[1]["player_id"]),
    )
    last = None
    rank = 0
    for place, (average, row) in enumerate(ranked, start=1):
        if average != last:
            last = average
            rank = place
        shown = (Decimal(average.numerator) / Decimal(average.denominator)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP,
        )
        row["score"] = format(shown, "f").rstrip("0").rstrip(".")
        row["rank"] = rank
    return [row for _, row in ranked]


def settled_trial_results(trials):
    return list(trials.filter(standings__isnull=False).order_by("reveal_at", "pk").values_list("standings", flat=True))


@transaction.atomic
def _publish_trial_week(group_id, board_id):
    group = RoomGroup.objects.select_for_update().filter(pk=group_id).first()
    if group is None:
        return False
    board = group.oracle_weeks.filter(pk=board_id, standings__isnull=True).first()
    if board is None:
        return False
    trials = list(week_trials(group, board.starts_on).order_by("reveal_at", "pk").values_list("standings", flat=True))
    if any(result is None for result in trials):
        return False
    board.standings = weekly_standings(trials)
    board.trial_count = len(trials)
    board.save(update_fields=["standings", "trial_count"])
    if board.standings:
        due = timezone.now()
        GroupTrialEmail.objects.bulk_create(
            GroupTrialEmail(
                group=group, week_start=board.starts_on, recipient_id=recipient_id,
                kind=GroupTrialEmail.Kind.WEEKLY, due_at=due,
            )
            for recipient_id in group_players(group).values_list("pk", flat=True)
        )
    return True


def settle_trial_weeks(*, at=None):
    starts_this_week = week_start(at if at is not None else timezone.now())
    due = WeeklyOracleBoard.objects.filter(starts_on__lt=starts_this_week, standings__isnull=True)
    rows = due.order_by("starts_on", "pk").values_list("group_id", "pk")
    finalized = 0
    for group_id, board_id in rows.iterator():
        finalized += _publish_trial_week(group_id, board_id)
        if finalized >= FINALIZATION_BATCH:
            break
    return finalized


def weekly_trial_message(job):
    from .trial_email import trial_public_url

    board = job.group.oracle_weeks.filter(starts_on=job.week_start).first()
    if not board or not board.standings:
        return None
    last_day = board.starts_on + WEEK - timedelta(days=1)
    url = trial_public_url("chess:weekly-oracle", (job.group_id, board.starts_on.isoformat()))
    subject = "ChessOracle｜神諭試煉週榜已結算"
    body = (
        f"「{job.group.name}」的神諭試煉週榜已公布。\n"
        f"結算週期（台北）{board.starts_on:%Y/%m/%d} – {last_day:%Y/%m/%d}\n"
        f"{url}\n\nChessOracle"
    )
    return subject, body
