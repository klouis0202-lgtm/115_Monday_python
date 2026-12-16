from django import forms
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe

from apps.accounts.display_names import public_display_name

from .forms import RecordDateFilter
from .group_membership import groups_for_player
from .models import Game, GroupGameShare, RoomGroup
from .replay_views import replay_context


def active_group_shares(user, group_id):
    return GroupGameShare.objects.filter(
        group_id=group_id,
        group__in=groups_for_player(user),
        game__in=Game.objects.visible(),
        game__status=Game.Status.FINISHED,
        game__room__owner_id=F("sharer_id"),
    )


def get_active_group_share(user, group_id, share_id):
    return get_object_or_404(
        active_group_shares(user, group_id).select_related("game", "group", "sharer", "sharer__profile"),
        pk=share_id,
    )


def lock_share_group(user, group_id):
    group = get_object_or_404(RoomGroup.objects.select_for_update(), pk=group_id)
    if not groups_for_player(user).filter(pk=group.pk).exists():
        raise Http404
    return group


@login_required
@require_POST
@transaction.atomic
def share_group_game(request, game_id):
    try:
        group_id = forms.IntegerField(min_value=1).clean(request.POST.get("group"))
    except forms.ValidationError:
        raise Http404
    group = lock_share_group(request.user, group_id)
    game = get_object_or_404(
        Game.objects.visible().select_for_update(),
        pk=game_id, room__owner=request.user, status=Game.Status.FINISHED,
    )
    share, _ = GroupGameShare.objects.get_or_create(group=group, game=game, defaults={"sharer": request.user})
    return redirect("chess:group-game-replay", group_id=group.pk, share_id=share.pk)


@never_cache
@login_required
@require_safe
def group_shared_games(request, group_id):
    group = get_object_or_404(groups_for_player(request.user), pk=group_id)
    date_filter = RecordDateFilter(request.GET)
    shares = active_group_shares(request.user, group_id).select_related(
        "game", "sharer", "sharer__profile",
    ).defer("game__moves").order_by("-created_at", "-pk")
    page = Paginator(date_filter.apply(shares, "game__date"), 10).get_page(request.GET.get("page"))
    entries = [(share, public_display_name(share.sharer)) for share in page]
    return render(request, "chess/group_shared_games.html", {
        "group": group, "page": page, "entries": entries, "date_filter": date_filter,
    })


@login_required
@require_POST
@transaction.atomic
def withdraw_group_game(request, group_id, share_id):
    lock_share_group(request.user, group_id)
    share = get_object_or_404(active_group_shares(request.user, group_id), pk=share_id, sharer=request.user)
    share.delete()
    return redirect("chess:group-shared-games", group_id=group_id)


@never_cache
@login_required
@require_safe
def group_game_replay(request, group_id, share_id):
    share = get_active_group_share(request.user, group_id, share_id)
    context = {
        "share": share, "game": share.game,
        "sharer_name": public_display_name(share.sharer),
        **replay_context(share.game, include_summary=True),
    }
    return render(request, "chess/group_game_replay.html", context)
