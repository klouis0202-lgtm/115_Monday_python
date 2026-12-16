"""Authenticated browser entry points for anonymous challenge positions."""
from uuid import uuid4
from zoneinfo import ZoneInfo

import chess
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Q
from django.db.models.functions import TruncDate
from django.http import Http404, HttpResponseNotFound, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe
from kombu.exceptions import OperationalError
from redis.exceptions import RedisError

from apps.accounts.display_names import public_display_name

from .board import board_context
from .challenge_results import answer_result, leaderboard, question_board
from .challenge_scoring import POINTS_PER_VERSION
from .challenge_sessions import QUESTION_COUNT, open_challenge
from .forms import RecordDateFilter
from .group_membership import group_players, groups_for_player
from .models import Challenge, ChallengeAnswer, ChallengeInvitee, Room, RoomGroup
from .tasks import process_chess_challenges


def wake_challenge_worker():
    try:
        if cache.add("chess:challenge:wake", True, timeout=15):
            process_chess_challenges.apply_async(expires=25, retry=False)
    except (OperationalError, RedisError, TimeoutError):
        # Periodic recovery can start the saved work after the broker returns.
        pass


def visible_trials():
    return Challenge.objects.filter(room__access_revoked_at__isnull=True)


def filter_trial_date(trials, date_filter):
    return date_filter.apply(trials.alias(creation_date=TruncDate("created_at", tzinfo=ZoneInfo("Asia/Taipei"))),
                             "creation_date")


def home_context(player, params=None):
    date_filter = RecordDateFilter(params)
    challenges = visible_trials().filter(host=player, reveal_at__isnull=True).order_by("-created_at")
    group_history = visible_trials().filter(
        reveal_at__lte=timezone.now(), questions__answers__player=player,
    ).distinct().order_by("-reveal_at")
    return {
        "date_filter": date_filter,
        "challenges": filter_trial_date(challenges, date_filter)[:50],
        "group_history": filter_trial_date(group_history, date_filter)[:50],
    }


@never_cache
@login_required
@require_safe
def challenge_home(request):
    return render(request, "chess/challenge_home.html", home_context(request.user, request.GET))


def solo_trial_for(host, *, room=None):
    trial = Challenge.objects.filter(host=host, room=room, reveal_at__isnull=True).annotate(
        answer_count=Count("questions__answers", filter=Q(questions__answers__player=host)),
    ).filter(answer_count__lt=QUESTION_COUNT).order_by("-created_at").first()
    return trial if trial is not None else open_challenge(host, room=room)


@never_cache
@login_required
@require_POST
def challenge_start(request):
    with transaction.atomic():
        host = get_user_model().objects.select_for_update().get(pk=request.user.pk)
        challenge = solo_trial_for(host)
    if challenge is None:
        wake_challenge_worker()
        return render(request, "chess/challenge_home.html", home_context(host) | {"preparing": True}, status=503)
    return redirect("chess:challenge-play", challenge_id=challenge.public_id)


@never_cache
@login_required
@require_safe
def room_trials(request, room_id):
    room = Room.objects.visible().filter(pk=room_id, owner=request.user).first()
    if room is None:
        return HttpResponseNotFound()
    trials = room.trials.filter(host=request.user).order_by("-created_at")
    date_filter = RecordDateFilter(request.GET)
    return render(request, "chess/room_trials.html", {
        "room": room, "trials": filter_trial_date(trials, date_filter), "date_filter": date_filter,
    })


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def room_trial_create(request, room_id):
    with transaction.atomic():
        rooms = Room.objects.visible().filter(pk=room_id, owner=request.user)
        if request.method == "POST":
            rooms = rooms.select_for_update()
        room = rooms.first()
        if room is None:
            return HttpResponseNotFound()
        context = {"room": room, "trial_room_id": room.pk}
        if request.method != "POST":
            return render(request, "chess/room_trial_create.html", context)
        trial = solo_trial_for(request.user, room=room)
    if trial is not None:
        return redirect("chess:challenge-play", challenge_id=trial.public_id)
    wake_challenge_worker()
    return render(request, "chess/room_trial_create.html", context | {"preparing": True}, status=503)


class TrialInviteesField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, player):
        return public_display_name(player)


class GroupChallengeForm(forms.Form):
    name = forms.CharField(label="場次名稱", max_length=100)
    invitation_key = forms.UUIDField(widget=forms.HiddenInput, initial=uuid4)
    reveal_at = forms.DateTimeField(
        label="截止與公布時間（台北時間）",
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
    )
    invitees = TrialInviteesField(
        get_user_model().objects.none(), widget=forms.CheckboxSelectMultiple, label="邀請群組成員",
    )

    def __init__(self, group, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["invitees"].queryset = group_players(group).select_related("profile").order_by("pk")

    def clean_reveal_at(self):
        reveal_at = self.cleaned_data["reveal_at"]
        if reveal_at <= timezone.now():
            raise forms.ValidationError("請選擇未來的日期與時間。")
        return reveal_at


def group_for_player(player, group_id, *, lock=False):
    if group_id is None:
        return None
    if lock and not RoomGroup.objects.select_for_update().filter(pk=group_id).exists():
        return None
    return groups_for_player(player).filter(pk=group_id).first()


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def challenge_group(request, group_id):
    preparing = False
    status = 200
    with timezone.override("Asia/Taipei"), transaction.atomic():
        posting = request.method == "POST"
        group = group_for_player(request.user, group_id, lock=posting)
        if group is None:
            return HttpResponseNotFound()
        form = GroupChallengeForm(group, request.POST if posting else None)
        if posting:
            if not form.is_valid():
                status = 400
            else:
                settings = form.cleaned_data
                challenge = Challenge.objects.filter(
                    group=group, host=request.user, invitation_key=settings["invitation_key"],
                ).first()
                if challenge is None:
                    challenge = open_challenge(request.user, group=group, **settings)
                if challenge:
                    return redirect("chess:challenge-play", challenge_id=challenge.public_id)
                preparing, status = True, 503
        if preparing:
            transaction.on_commit(wake_challenge_worker)
        date_filter = RecordDateFilter(request.GET)
        invited = ChallengeInvitee.objects.filter(challenge=OuterRef("pk"), player=request.user)
        challenges = visible_trials().filter(group=group).filter(
            Q(invitation_key__isnull=True) | Q(host=request.user) | Exists(invited),
        ).order_by("-created_at")
        return render(request, "chess/challenge_group.html", {
            "group": group, "form": form, "preparing": preparing,
            "trial_group_id": group.pk,
            "date_filter": date_filter,
            "challenges": filter_trial_date(challenges, date_filter)[:50],
        }, status=status)


def match_for_player(player, challenge_id, *, lock=False, answering=False):
    matches = visible_trials().filter(public_id=challenge_id)
    challenge = matches.first()
    if challenge is None:
        return None
    if challenge.reveal_at is None:
        if challenge.host_id != player.pk:
            return None
    else:
        if group_for_player(player, challenge.group_id, lock=lock) is None:
            return None
        if challenge.invitation_key and (answering or challenge.host_id != player.pk):
            if not challenge.invitees.filter(player=player).exists():
                return None
    if lock:
        if challenge.room_id and not Room.objects.visible().select_for_update().filter(pk=challenge.room_id).exists():
            return None
        return matches.select_for_update(of=("self",)).first()
    return challenge


@never_cache
@login_required
@require_safe
def challenge_play(request, challenge_id):
    challenge = match_for_player(request.user, challenge_id)
    if challenge is None:
        return HttpResponseNotFound()
    return render_challenge(request, challenge)


@never_cache
@login_required
@require_safe
def challenge_history(request, challenge_id):
    challenge = visible_trials().filter(
        public_id=challenge_id, reveal_at__lte=timezone.now(), questions__answers__player=request.user,
    ).first()
    if challenge is None:
        return HttpResponseNotFound()
    return render_challenge(request, challenge, private_history=True)


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def challenge_delete(request, challenge_id):
    posting = request.method == "POST"
    with transaction.atomic():
        challenge = match_for_player(request.user, challenge_id, lock=posting)
        if challenge is None or challenge.host_id != request.user.pk:
            raise Http404
        if challenge.room_id:
            back_url = reverse("chess:room-trials", args=[challenge.room_id])
        elif challenge.group_id:
            back_url = reverse("chess:challenge-group", args=[challenge.group_id])
        else:
            back_url = reverse("chess:challenge-home")
        if posting:
            challenge.delete()
            return redirect(back_url)
    return render(request, "chess/confirm_record_delete.html", {
        "title": "刪除神諭試煉",
        "record_name": challenge.name or f"個人試煉 · {timezone.localtime(challenge.created_at):%Y/%m/%d %H:%M}",
        "consequence": "這場試煉的題目、作答和分數都會永久刪除。",
        "back_url": back_url,
    })


def render_challenge(request, challenge, *, private_history=False):
    questions = list(challenge.questions.all())
    closed = challenge.reveal_at is not None and timezone.now() >= challenge.reveal_at
    invited_trial = challenge.invitation_key is not None
    host_observing = (
        invited_trial and not private_history and not challenge.invitees.filter(player=request.user).exists()
    )
    answers = {answer.question_id: answer for answer in ChallengeAnswer.objects.filter(
        question__challenge=challenge, player=request.user,
    )}
    active = next((question for question in questions if question.pk not in answers), questions[0] if questions else None)
    number = request.GET.get("question")
    if number:
        active = next((question for question in questions if str(question.number) == number), active)
    if host_observing:
        active = None
    question_points = POINTS_PER_VERSION.get(challenge.scoring_version, POINTS_PER_VERSION["1"])
    trial_group_id = challenge.group_id
    if private_history and group_for_player(request.user, trial_group_id) is None:
        trial_group_id = None
    context = {
        "challenge_id": challenge.public_id, "answer_count": len(answers), "challenge_label": challenge.name,
        "reveal_at": challenge.reveal_at, "closed": closed,
        "question_links": [] if host_observing else [
            {"number": question.number, "answered": question.pk in answers} for question in questions
        ],
        "trial_room_id": challenge.room_id if challenge.room_id and challenge.room.owner_id == request.user.pk else None,
        "trial_group_id": trial_group_id,
        "question_points": question_points, "total_points": QUESTION_COUNT * question_points,
        "invited_trial": invited_trial, "host_observing": host_observing,
    }
    complete = len(answers) == QUESTION_COUNT
    is_solo = challenge.reveal_at is None
    if closed or (is_solo and complete):
        awaiting_score = any(answer.score is None for answer in answers.values())
        context["revealed"] = True
        context["question"] = {"number": active.number} if active else None
        context["scoring"] = awaiting_score
        if not host_observing:
            context["total"] = sum(answer.score for answer in answers.values()) if (
                (complete or invited_trial) and not awaiting_score
            ) else None
            context["incomplete"] = not complete
        if active and (closed or not awaiting_score):
            answer = answers.get(active.pk)
            result = answer_result(active, answer, request.GET.get("line"))
            if invited_trial and answer is None and "result" in result:
                result["result"]["score"] = 0
            result["question"]["legal_moves"] = []
            context.update(result)
        if closed and not private_history:
            context["leaderboard_visible"] = True
            context["standings"] = challenge.standings if invited_trial else leaderboard(challenge)
        return render(request, "chess/challenge_result.html", context)
    display = None
    if active:
        board = question_board(active)
        orientation = "white" if board.turn else "black"
        answered = answers.get(active.pk)
        display = {
            **board_context(board.fen(), orientation), "number": active.number,
            "move": answered.move if answered else "",
            "legal_moves": [] if answered or closed else [move.uci() for move in board.legal_moves],
        }
    return render(request, "chess/challenge_play.html", context | {"question": display})


@never_cache
@login_required
@require_POST
def challenge_answer(request, challenge_id, number):
    move_text = request.POST.get("move", "")
    with transaction.atomic():
        challenge = match_for_player(request.user, challenge_id, lock=True, answering=True)
        if challenge is None:
            return HttpResponseNotFound()
        question = challenge.questions.filter(number=number).first()
        if question is None:
            return HttpResponseNotFound()
        previous = question.answers.filter(player=request.user).first()
        if previous is not None:
            if previous.move == move_text:
                return JsonResponse({"accepted": True, "move": previous.move})
            return JsonResponse({"error": "already_answered"}, status=409)
        if challenge.reveal_at is not None and timezone.now() >= challenge.reveal_at:
            return JsonResponse({"error": "closed"}, status=409)
        board = question_board(question)
        try:
            move = chess.Move.from_uci(move_text)
        except ValueError:
            return JsonResponse({"error": "illegal_move"}, status=400)
        if move not in board.legal_moves:
            return JsonResponse({"error": "illegal_move"}, status=400)
        answer = question.answers.create(player=request.user, move=move.uci())
        transaction.on_commit(wake_challenge_worker)
    return JsonResponse({"accepted": True, "move": answer.move})
