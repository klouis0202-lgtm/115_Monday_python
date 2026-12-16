"""Grade confirmed moves against their frozen challenge evidence."""

import logging

import chess
from django.core.cache import cache
from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Sum
from django.utils import timezone

from apps.accounts.display_names import public_display_name

from .challenge_analysis import request_analysis
from .gameplay import describe_move
from .models import Challenge, ChallengeAnswer
from .review_moments import evaluation_text

logger = logging.getLogger(__name__)
CURSOR_KEY = "chess:challenge:scoring-cursor"
MAX_SETTLEMENT_BATCH = 20
FULL_CREDIT_LOSS = 25
PARTIAL_CREDIT_LOSS = 100
CLEAR_ADVANTAGE = 100
POINTS_PER_VERSION = {"1": 2, "2": 20}


def _grade(recommended, played):
    if played["kind"] == "mate":
        if played["side"] == "player":
            explanation = "這手立即將殺。" if played["distance"] == 0 else "這手保住強制將殺。"
            return 2, explanation
        return 0, "這手讓對手取得強制將殺。"
    if recommended["kind"] == "mate":
        if played["cp"] >= CLEAR_ADVANTAGE:
            return 1, "這手錯過強制將殺，但仍保有明顯優勢。"
        return 0, "這手錯過強制將殺，且未保有明顯優勢。"

    loss = max(0, recommended["cp"] - played["cp"])
    if loss <= FULL_CREDIT_LOSS:
        return 2, "這手與推薦走法的評價接近。"
    if loss <= PARTIAL_CREDIT_LOSS:
        return 1, "這手比推薦走法損失部分評價。"
    return 0, "這手比推薦走法損失較多評價。"


def _grade_v2(recommended, played, *, matches):
    if matches:
        return 20, ""
    if played["kind"] == "mate":
        if played["side"] == "player":
            return 19, "這手同樣達成或保住強制將殺。"
        return 0, "這手讓對手取得強制將殺。"
    if recommended["kind"] == "mate":
        if played["cp"] >= CLEAR_ADVANTAGE:
            return 10, "這手錯過強制將殺，但仍保有明顯優勢。"
        return 0, "這手錯過強制將殺，且未保有明顯優勢。"
    loss = max(0, recommended["cp"] - played["cp"])
    points = max(0, 19 - loss // 5)
    return points, f"這手相較於首選損失 {loss} 厘兵。"


def line_feedback(board, entry):
    evaluation = entry["evaluation"]
    move, *replies = entry["line"]
    if move != entry["move"]:
        raise ValueError("Variation must start with its recorded move")
    piece_move = board.parse_uci(move)
    if not piece_move:
        raise ValueError("Variation cannot contain a null move")
    san = board.san(piece_move)
    text = describe_move(board, piece_move, san)
    line_board = board.copy()
    line_board.push(piece_move)
    if replies:
        reply = line_board.parse_uci(replies[0])
        if not reply:
            raise ValueError("Variation cannot contain a null reply")
        text += f"引擎變化中的第一個應手是 {line_board.san(reply)}。"
    if evaluation["kind"] == "mate" and evaluation["distance"] == 0:
        outcome = "立即將殺" if evaluation["side"] == "player" else "立即遭將殺"
    else:
        outcome = evaluation_text(evaluation, "落子方", "對手")
    return san, f"{text}引擎評價為{outcome}。"


def _settlement(answer):
    question = answer.question
    version = question.challenge.scoring_version
    if version not in POINTS_PER_VERSION:
        raise ValueError("Unsupported scoring version")
    recommended = question.solution[0]
    played = next((entry for entry in question.solution if entry["move"] == answer.move), None)
    if played is None:
        analysis = request_analysis(
            question.history_fen, question.history_moves, question.challenge.engine_settings,
            move=answer.move,
        )
        if not analysis.result:
            return None
        played = analysis.result[0]
        if played["move"] != answer.move:
            raise ValueError("Analysis result does not match the answer")

    board = chess.Board(question.history_fen)
    for move in question.history_moves:
        if not board.push_uci(move):
            raise ValueError("Challenge history cannot contain a null move")
    san, played_text = line_feedback(board, played)
    recommendation_san, recommended_text = line_feedback(board, recommended)
    matches = answer.move == recommended["move"]
    if version == "2":
        grade, reason = _grade_v2(recommended["evaluation"], played["evaluation"], matches=matches)
    else:
        grade, reason = _grade(recommended["evaluation"], played["evaluation"])
    if matches:
        comment = f"作答 {san} 與推薦相同。{played_text}"
    else:
        comment = f"作答 {san}。{played_text}推薦 {recommendation_san}。{recommended_text}{reason}"
    return grade, {"move": san, "line": played["line"], "comment": comment}


def settle_pending_answers(limit=MAX_SETTLEMENT_BATCH):
    """Score a bounded batch, cycling so one deferred answer cannot block others."""
    batch_size = max(0, min(limit, MAX_SETTLEMENT_BATCH))
    if not batch_size:
        return 0
    pending = ChallengeAnswer.objects.filter(score__isnull=True).select_related("question__challenge")
    rows = list(pending.filter(pk__gt=cache.get(CURSOR_KEY, 0)).order_by("pk")[:batch_size])
    if not rows:
        cache.delete(CURSOR_KEY)
        return 0
    settled = 0
    for answer in rows:
        try:
            result = _settlement(answer)
        except (IndexError, TypeError, ValueError, KeyError) as exc:
            logger.info("Challenge answer %s deferred (%s)", answer.pk, type(exc).__name__)
            continue
        if result is not None:
            score, feedback = result
            settled += pending.filter(pk=answer.pk).update(score=score, feedback=feedback)
    if pending.filter(pk__gt=rows[-1].pk).exists():
        cache.set(CURSOR_KEY, rows[-1].pk, timeout=None)
    else:
        cache.delete(CURSOR_KEY)
    return settled


@transaction.atomic
def _publish_group_trial(pk, cutoff):
    trial = Challenge.objects.select_for_update().filter(pk=pk, standings__isnull=True).first()
    if trial is None or trial.group_id is None:
        return False
    answers = ChallengeAnswer.objects.filter(question__challenge=trial)
    if answers.filter(score__isnull=True).exists():
        return False
    results = {
        item["player_id"]: item
        for item in answers.values("player_id").annotate(total=Sum("score"), answered=Count("pk"))
    }
    rows = []
    for invitee in trial.invitees.select_related("player__profile"):
        result = results.get(invitee.player_id)
        rows.append({
            "player_id": invitee.player_id,
            "name": public_display_name(invitee.player),
            "total": result["total"] if result else 0,
            "answered": result["answered"] if result else 0,
        })
    rows.sort(key=lambda row: (-row["total"], row["player_id"]))
    previous_score = None
    rank = 0
    for place, row in enumerate(rows, start=1):
        if row["total"] != previous_score:
            rank = place
            previous_score = row["total"]
        row["rank"] = rank
    trial.standings = rows
    trial.settled_at = cutoff
    trial.save(update_fields=["standings", "settled_at"])
    return True


def settle_group_trials(*, at=None):
    cutoff = at if at is not None else timezone.now()
    pending = ChallengeAnswer.objects.filter(question__challenge=OuterRef("pk"), score__isnull=True)
    due = Challenge.objects.filter(
        group__isnull=False, invitation_key__isnull=False, reveal_at__lte=cutoff, standings__isnull=True,
    ).filter(~Exists(pending)).order_by("reveal_at", "pk").values_list("pk", flat=True)
    return sum(_publish_group_trial(pk, cutoff) for pk in list(due[:MAX_SETTLEMENT_BATCH]))
