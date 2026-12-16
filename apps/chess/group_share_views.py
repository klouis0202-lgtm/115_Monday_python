from django import forms
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F
from django.http import Http404, HttpResponseNotFound, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_http_methods, require_safe

from apps.accounts.avatars import avatar_response
from apps.accounts.display_names import public_display_name

from .forms import RecordDateFilter
from .group_membership import group_players, groups_for_player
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


COMMENT_PAGE_SIZE = 30


class CommentPageForm(forms.Form):
    before = forms.IntegerField(required=False, min_value=1, max_value=2**63 - 1)
    after = forms.IntegerField(required=False, min_value=1, max_value=2**63 - 1)

    def clean(self):
        values = super().clean()
        if values.get("before") and values.get("after"):
            raise forms.ValidationError("一次只能指定一個留言起點。")
        return values


class CommentForm(forms.Form):
    text = forms.CharField(max_length=2000)
    request_id = forms.UUIDField()


def comment_item(comment, share, *, avatar_allowed):
    avatar_url = None
    profile = getattr(comment.author, "profile", None)
    if avatar_allowed and profile and profile.avatar_key:
        avatar_url = reverse("chess:group-game-comment-avatar", args=(share.group_id, share.pk, comment.pk))
    return {
        "id": str(comment.pk),
        "author": public_display_name(comment.author) if comment.author else "已刪除帳號",
        "text": comment.text,
        "created_at": comment.created_at.isoformat(),
        "avatar_url": avatar_url,
    }


@transaction.atomic
def post_comment(request, group_id, share_id):
    lock_share_group(request.user, group_id)
    share = get_object_or_404(active_group_shares(request.user, group_id).only("game_id", "group_id"), pk=share_id)
    # Lock the source game and its room as well, so record revocation serializes with a post.
    get_object_or_404(Game.objects.visible().select_for_update().only("pk"), pk=share.game_id)
    form = CommentForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=400)
    comment, created = share.comments.get_or_create(
        author=request.user,
        request_id=form.cleaned_data["request_id"],
        defaults={"text": form.cleaned_data["text"]},
    )
    return JsonResponse(comment_item(comment, share, avatar_allowed=True), status=201 if created else 200)


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def group_game_comments(request, group_id, share_id):
    if request.method == "POST":
        return post_comment(request, group_id, share_id)
    share = get_object_or_404(active_group_shares(request.user, group_id).select_related("group"), pk=share_id)
    form = CommentPageForm(request.GET)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=400)
    comments = share.comments.select_related("author__profile")
    after = form.cleaned_data["after"]
    before = form.cleaned_data["before"]
    if after:
        comments = comments.filter(pk__gt=after).order_by("pk")
    else:
        if before:
            comments = comments.filter(pk__lt=before)
        comments = comments.order_by("-pk")
    rows = list(comments[:COMMENT_PAGE_SIZE + 1])
    page = rows[:COMMENT_PAGE_SIZE]
    if not after:
        page.reverse()
    author_ids = {row.author_id for row in page if row.author_id is not None}
    eligible = set(group_players(share.group).filter(pk__in=author_ids).values_list("pk", flat=True))
    return JsonResponse({
        "items": [comment_item(row, share, avatar_allowed=row.author_id in eligible) for row in page],
        "more": len(rows) > COMMENT_PAGE_SIZE,
    })


@never_cache
@login_required
@require_safe
def group_game_comment_avatar(request, group_id, share_id, comment_id):
    share = active_group_shares(request.user, group_id).select_related("group").filter(pk=share_id).first()
    if share is None:
        return HttpResponseNotFound()
    comment = share.comments.filter(pk=comment_id, author__in=group_players(share.group)).select_related(
        "author__profile",
    ).first()
    if comment is None:
        return HttpResponseNotFound()
    return avatar_response(comment.author)
