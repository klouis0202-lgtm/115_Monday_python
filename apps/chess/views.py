import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import DatabaseError, IntegrityError, transaction
from django.db.models import Count, Q
from django.core.paginator import Paginator
from django.core.cache import cache
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views import View
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST
from redis.exceptions import RedisError

from apps.accounts.display_names import public_display_name

from .forms import GameForm, GroupJoinForm, RecordDateFilter, RoomForm, RoomGroupForm, RoomRenameForm
from .group_membership import (
    JoinResult, allow_group_application, decide_group_application, groups_for_player, remove_group_member,
    submit_group_application,
)
from .models import Game, GroupApplication, Room, RoomGroup, new_group_code, new_room_code
from .board import board_context, saved_board
from .review import is_review_eligible
from .room_cache import invalidate_room_lists, room_list_key, room_list_version
from .weekly_oracle_views import current_week_context


logger = logging.getLogger(__name__)


def room_list_data(request, group_id=None):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'authentication_required'}, status=401)
    rooms = Room.objects.visible().filter(owner=request.user).select_related('owner', 'owner__profile', 'group')
    query = request.GET.get('q', '').strip() if group_id is None else ''
    if group_id is not None:
        group = get_object_or_404(groups_for_player(request.user), pk=group_id)
        rooms = rooms.filter(group=group)
    else:
        rooms = rooms.filter(name__icontains=query)
    try:
        page_number = int(request.GET.get('page', '1'))
        if page_number < 1:
            raise ValueError
    except ValueError:
        return JsonResponse({'error': 'invalid_page'}, status=400)
    key = room_list_key(request.user.pk, room_list_version(request.user.pk), group_id, query, page_number)
    cached = cache.get(key)
    if cached is not None:
        return JsonResponse(cached)
    paginator = Paginator(rooms.order_by('-created_at', '-id'), 5)
    page = paginator.page(min(page_number, paginator.num_pages))
    items = [{'id': room.pk, 'name': room.name, 'code': room.code,
              'detail_url': reverse('chess:room-detail', args=[room.pk]),
              'owner_name': public_display_name(room.owner),
              'group_name': room.group.name if room.group else None} for room in page]
    result = {'items': items, 'page': page.number, 'page_size': paginator.per_page,
              'total': paginator.count, 'total_pages': paginator.num_pages}
    cache.set(key, result)
    return JsonResponse(result)


@require_POST
def delete_room(request, room_id, group_id=None):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'authentication_required'}, status=401)
    with transaction.atomic():
        rooms = Room.objects.visible().filter(owner=request.user)
        if group_id is not None:
            group = get_object_or_404(RoomGroup.objects.select_for_update(), pk=group_id, owner=request.user)
            rooms = rooms.filter(group=group)
        room = get_object_or_404(rooms.select_for_update(), pk=room_id)
        room.access_revoked_at = timezone.now()
        room.save(update_fields=["access_revoked_at"])
        transaction.on_commit(lambda: invalidate_room_lists(request.user.pk))
    return JsonResponse({'ok': True})


@require_POST
def delete_group(request, group_id):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'authentication_required'}, status=401)
    with transaction.atomic():
        group = get_object_or_404(RoomGroup.objects.select_for_update(), pk=group_id, owner=request.user)
        owner_ids = set(group.rooms.values_list("owner_id", flat=True))
        owner_ids.add(request.user.pk)
        group.delete()
        for owner_id in owner_ids:
            transaction.on_commit(lambda owner_id=owner_id: invalidate_room_lists(owner_id))
    return JsonResponse({'ok': True})


def group_options(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'authentication_required'}, status=401)
    try:
        page_number = int(request.GET.get('page', '1'))
        if page_number < 1:
            raise ValueError
    except ValueError:
        return JsonResponse({'error': 'invalid_page'}, status=400)
    paginator = Paginator(RoomGroup.objects.filter(owner=request.user).order_by('name', 'id'), 10)
    page = paginator.page(min(page_number, paginator.num_pages))
    return JsonResponse({'items': [{'id': group.pk, 'name': group.name} for group in page],
                         'page': page.number, 'total_pages': paginator.num_pages})


class RoomCreateView(LoginRequiredMixin, View):
    template_name = "chess/room_form.html"

    def get(self, request, group_id=None):
        group = get_object_or_404(groups_for_player(request.user), pk=group_id) if group_id is not None else None
        form = RoomForm(user=request.user, group=group)
        return render(request, self.template_name, {"form": form, "group": group})

    def post(self, request, group_id=None):
        groups = groups_for_player(request.user)
        group = get_object_or_404(groups, pk=group_id) if group_id is not None else None
        form = RoomForm(request.POST, user=request.user, group=group)
        if form.is_valid():
            with transaction.atomic():
                room = form.save(commit=False)
                room.owner = request.user
                selected_group = group or room.group
                if selected_group is not None:
                    room.group = get_object_or_404(groups.select_for_update(), pk=selected_group.pk)
                for attempt in range(5):
                    if attempt:
                        room.code = new_room_code()
                    try:
                        with transaction.atomic():
                            room.save(force_insert=True)
                    except IntegrityError:
                        if not Room.objects.filter(code=room.code).exists():
                            raise
                    else:
                        transaction.on_commit(lambda: invalidate_room_lists(request.user.pk))
                        return redirect("chess:room-detail", room_id=room.id)
            form.add_error(None, "暫時無法產生房間代碼，請稍後再試。")
        return render(request, self.template_name, {"form": form, "group": group}, status=400)


class RoomListView(LoginRequiredMixin, View):
    def get(self, request):
        return render(request, "chess/room_list.html", {"player_name": public_display_name(request.user)})


class RoomDetailView(LoginRequiredMixin, View):
    def get(self, request, room_id):
        room = get_object_or_404(
            Room.objects.visible().select_related("owner", "owner__profile", "group"), pk=room_id, owner=request.user,
        )
        keyword = request.GET.get("q", "").strip()
        date_filter = RecordDateFilter(request.GET)
        games = room.games.visible()
        if keyword:
            games = games.filter(Q(name__icontains=keyword) | Q(code__icontains=keyword))
        return render(request, "chess/room_detail.html", {
            "room": room,
            "owner_name": public_display_name(room.owner),
            "game_form": GameForm(),
            "games": date_filter.apply(games, "date"),
            "keyword": keyword,
            "date_filter": date_filter,
        })


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def rename_room(request, room_id):
    rooms = Room.objects.visible().filter(owner=request.user)
    posting = request.method == "POST"
    with transaction.atomic():
        room = get_object_or_404(rooms.select_for_update() if posting else rooms, pk=room_id)
        form = RoomRenameForm(request.POST if posting else None, instance=room)
        if posting and form.is_valid():
            room.save(update_fields=["name"])
            transaction.on_commit(lambda: invalidate_room_lists(room.owner_id))
            messages.success(request, "房間名稱已更新。")
            return redirect("chess:room-detail", room_id=room.pk)

    return render(request, "chess/rename_form.html", {
        "form": form,
        "title": "修改房間名稱",
        "detail_url": reverse("chess:room-detail", args=[room.pk]),
    }, status=400 if posting else 200)


class GameCreateView(LoginRequiredMixin, View):
    def post(self, request, room_id):
        rooms = Room.objects.visible().filter(pk=room_id, owner=request.user)
        room = get_object_or_404(rooms)
        form = GameForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    get_object_or_404(rooms.select_for_update())
                    game = form.save(commit=False)
                    game.room = room
                    game.save()
            except IntegrityError:
                form.add_error(None, "暫時無法建立對局，請重新送出。")
            else:
                messages.success(request, "對局已建立，棋盤已準備完成。")
                return redirect("chess:game-detail", game_id=game.id)
        return render(request, "chess/room_detail.html", {
            "room": room,
            "owner_name": public_display_name(request.user),
            "game_form": form,
            "games": room.games.visible(),
            "date_filter": RecordDateFilter(),
        }, status=400)


class GameDetailView(LoginRequiredMixin, View):
    def get(self, request, game_id):
        game = get_object_or_404(Game.objects.visible().select_related("room", "room__owner"),
                                 pk=game_id, room__owner=request.user)
        if game.status == Game.Status.LEGACY:
            messages.info(request, "這筆舊資料沒有西洋棋局面，請建立新對局。")
            return redirect("chess:room-detail", room_id=game.room_id)
        context = {"game": game, "room": game.room}
        context.update(board_context(game.current_fen, game.player_color))
        context["computer_turn"] = (
            game.mode == Game.Mode.COMPUTER and game.status == Game.Status.ONGOING
            and not context["board_error"] and context["turn_color"] != game.player_color
        )
        context["legal_moves"] = []
        if game.status == Game.Status.ONGOING and not (context["board_error"] or context["computer_turn"]):
            try:
                position = saved_board(game)
            except (TypeError, ValueError):
                pass
            else:
                if position.is_valid():
                    context["legal_moves"] = [move.uci() for move in position.legal_moves]
        context["show_game_review"] = is_review_eligible(game)
        if game.status == Game.Status.FINISHED:
            context["share_groups"] = groups_for_player(request.user)
        return render(request, "chess/game_detail.html", context)


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def delete_game(request, game_id):
    games = Game.objects.filter(pk=game_id, room__owner=request.user, room__access_revoked_at__isnull=True)
    if request.method == "POST":
        with transaction.atomic():
            game = get_object_or_404(games.select_for_update())
            if game.access_revoked_at is None:
                game.access_revoked_at = timezone.now()
                game.save(update_fields=["access_revoked_at"])
        return redirect("chess:room-detail", room_id=game.room_id)

    game = get_object_or_404(games.visible())
    return render(request, "chess/confirm_record_delete.html", {
        "title": "刪除棋局",
        "record_name": game.name,
        "consequence": "刪除後，這場棋局將從清單及搜尋結果移除，對局與群組分享連結也會失效。",
        "back_url": reverse("chess:room-detail", args=[game.room_id]),
    })


class RoomGroupCreateView(LoginRequiredMixin, View):
    template_name = "chess/group_form.html"

    def get(self, request):
        return render(request, self.template_name, {"form": RoomGroupForm()})

    def post(self, request):
        form = RoomGroupForm(request.POST)
        if form.is_valid():
            group = form.save(commit=False)
            group.owner = request.user
            for _ in range(5):
                group.join_code = new_group_code()
                try:
                    with transaction.atomic():
                        group.save(force_insert=True)
                except IntegrityError:
                    if RoomGroup.objects.filter(owner=request.user, name=group.name).exists():
                        form.add_error("name", "你已建立同名群組，請使用其他名稱。")
                        break
                    if not RoomGroup.objects.filter(join_code=group.join_code).exists():
                        raise
                else:
                    messages.success(request, "群組已建立。")
                    return redirect("chess:group-detail", group_id=group.pk)
            else:
                form.add_error(None, "暫時無法產生群組代碼，請稍後再試。")
        return render(request, self.template_name, {"form": form}, status=400)


class RoomGroupListView(LoginRequiredMixin, View):
    def get(self, request):
        return self.render_groups(request, GroupJoinForm())

    def render_groups(self, request, join_form, status=200):
        keyword = request.GET.get("q", "").strip()
        groups = groups_for_player(request.user).annotate(
            room_count=Count("rooms", filter=Q(rooms__owner=request.user, rooms__access_revoked_at__isnull=True)),
        )
        if keyword:
            groups = groups.filter(name__icontains=keyword)
        return render(request, "chess/group_list.html", {
            "groups": groups, "keyword": keyword, "join_form": join_form,
        }, status=status)

    def post(self, request):
        form = GroupJoinForm(request.POST)
        try:
            if not allow_group_application(request.user.pk):
                form.add_error(None, "申請次數過多，請稍後再試。")
                return self.render_groups(request, form, status=429)
            if not form.is_valid():
                return self.render_groups(request, form, status=400)
            result = submit_group_application(form.cleaned_data["join_code"], request.user)
        except (DatabaseError, RedisError, OSError):
            logger.exception("Could not submit group application")
            form.add_error(None, "暫時無法送出申請，請稍後再試。")
            return self.render_groups(request, form, status=503)

        if result == JoinResult.INVALID:
            form.add_error("join_code", "找不到這個群組代碼。")
            return self.render_groups(request, form, status=400)
        messages.info(request, {
            JoinResult.ADMIN: "你是這個群組的管理員。",
            JoinResult.MEMBER: "你已加入這個群組。",
            JoinResult.PENDING: "已有一筆加入申請等待審核。",
            JoinResult.SUBMITTED: "已送出加入申請，請等候管理員審核。",
        }[result])
        return redirect("chess:group-list")


class RoomGroupDetailView(LoginRequiredMixin, View):
    def get(self, request, group_id):
        group = get_object_or_404(groups_for_player(request.user).select_related("owner__profile"), pk=group_id)
        is_admin = group.owner_id == request.user.pk
        applications = group.applications.select_related(
            "applicant", "applicant__profile",
        ).order_by("created_at", "pk")
        members = [
            {"id": application.pk, "name": public_display_name(application.applicant)}
            for application in applications.filter(status=GroupApplication.Status.APPROVED).exclude(applicant=group.owner)
        ]
        pending = []
        if is_admin:
            pending = [
                {"id": item.pk, "name": public_display_name(item.applicant), "created": item.created_at}
                for item in applications.filter(status=GroupApplication.Status.PENDING)
            ]
        return render(request, "chess/group_detail.html", {
            "group": group,
            "is_group_admin": is_admin,
            "administrator_name": public_display_name(group.owner),
            "members": members,
            "applications": pending,
            **current_week_context(group),
        })


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def rename_group(request, group_id):
    groups = RoomGroup.objects.filter(owner=request.user)
    posting = request.method == "POST"
    with transaction.atomic():
        group = get_object_or_404(groups.select_for_update() if posting else groups, pk=group_id)
        form = RoomGroupForm(request.POST if posting else None, instance=group)
        if posting and form.is_valid():
            try:
                with transaction.atomic():
                    group.save(update_fields=["name"])
            except IntegrityError:
                if not groups.exclude(pk=group.pk).filter(name=group.name).exists():
                    raise
                form.add_error("name", "你已建立同名群組，請使用其他名稱。")
            else:
                owner_ids = Room.objects.visible().filter(group=group).values_list("owner_id", flat=True)
                for owner_id in set(owner_ids):
                    transaction.on_commit(lambda owner_id=owner_id: invalidate_room_lists(owner_id))
                messages.success(request, "群組名稱已更新。")
                return redirect("chess:group-detail", group_id=group.pk)

    return render(request, "chess/rename_form.html", {
        "form": form,
        "title": "修改群組名稱",
        "detail_url": reverse("chess:group-detail", args=[group.pk]),
    }, status=400 if posting else 200)


@login_required
@require_POST
def review_group_application(request, group_id, application_id):
    decision = request.POST.get("decision")
    if decision not in (GroupApplication.Status.APPROVED, GroupApplication.Status.REJECTED):
        return HttpResponseBadRequest("請選擇批准或拒絕。")

    try:
        changed = decide_group_application(group_id, application_id, request.user, decision)
    except DatabaseError:
        logger.exception("Could not review group application")
        messages.error(request, "暫時無法更新申請，請稍後再試。")
    else:
        if changed:
            messages.success(request, "已批准加入申請。" if decision == GroupApplication.Status.APPROVED else "已拒絕加入申請。")
        else:
            messages.info(request, "這筆申請已審核。")
    return redirect(reverse("chess:group-detail", args=[group_id]) + "#group-applications")


@login_required
@require_POST
def group_member_remove(request, group_id, application_id):
    try:
        removed = remove_group_member(group_id, application_id, request.user)
    except DatabaseError:
        logger.exception("Could not remove group member")
        messages.error(request, "暫時無法移除成員，請稍後再試。")
    else:
        if removed:
            messages.success(request, "已移除群組成員。")
        else:
            messages.info(request, "這筆成員資格已失效。")
    return redirect(reverse("chess:group-detail", args=[group_id]) + "#group-members")
