import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import DatabaseError, IntegrityError, transaction
from django.db.models import Count, Exists, OuterRef, Q
from django.core.paginator import Paginator
from django.core.cache import cache
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View
from django.views.decorators.http import require_POST
from redis.exceptions import RedisError

from apps.accounts.display_names import public_display_name

from .forms import GameForm, GroupJoinForm, RoomForm, RoomGroupForm
from .group_membership import JoinResult, allow_group_application, decide_group_application, submit_group_application
from .models import Game, GroupApplication, Room, RoomGroup, new_group_code
from .board import board_context
from .review import is_review_eligible
from .room_cache import invalidate_room_lists, room_list_key, room_list_version


logger = logging.getLogger(__name__)


def room_list_data(request, group_id=None):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'authentication_required'}, status=401)
    rooms = Room.objects.filter(owner=request.user).select_related('owner', 'owner__profile', 'group')
    query = request.GET.get('q', '').strip() if group_id is None else ''
    if group_id is not None:
        group = get_object_or_404(RoomGroup, pk=group_id, owner=request.user)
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
def delete_room(request, room_id):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'authentication_required'}, status=401)
    with transaction.atomic():
        get_object_or_404(Room, pk=room_id, owner=request.user).delete()
        transaction.on_commit(lambda: invalidate_room_lists(request.user.pk))
    return JsonResponse({'ok': True})


@require_POST
def delete_group(request, group_id):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'authentication_required'}, status=401)
    with transaction.atomic():
        get_object_or_404(RoomGroup, pk=group_id, owner=request.user).delete()
        transaction.on_commit(lambda: invalidate_room_lists(request.user.pk))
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

    def get(self, request):
        return render(request, self.template_name, {"form": RoomForm(user=request.user)})

    def post(self, request):
        form = RoomForm(request.POST, user=request.user)
        if form.is_valid():
            try:
                with transaction.atomic():
                    room = form.save(commit=False)
                    room.owner = request.user
                    room.save()
                    form.save_m2m()
                    transaction.on_commit(lambda: invalidate_room_lists(request.user.pk))
            except IntegrityError:
                form.add_error("code", "房間代碼無法使用，請換一個代碼再試一次。")
            else:
                return redirect("chess:room-detail", room_id=room.id)
        return render(request, self.template_name, {"form": form}, status=400)


class RoomListView(LoginRequiredMixin, View):
    def get(self, request):
        return render(request, "chess/room_list.html", {"player_name": public_display_name(request.user)})


class RoomDetailView(LoginRequiredMixin, View):
    def get(self, request, room_id):
        room = get_object_or_404(Room.objects.select_related("owner", "owner__profile", "group"), pk=room_id, owner=request.user)
        keyword = request.GET.get("q", "").strip()
        games = room.games.all()
        if keyword:
            games = games.filter(Q(name__icontains=keyword) | Q(code__icontains=keyword))
        return render(request, "chess/room_detail.html", {
            "room": room,
            "owner_name": public_display_name(room.owner),
            "game_form": GameForm(),
            "games": games,
            "keyword": keyword,
        })


class GameCreateView(LoginRequiredMixin, View):
    def post(self, request, room_id):
        room = get_object_or_404(Room, pk=room_id, owner=request.user)
        form = GameForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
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
            "games": room.games.all(),
        }, status=400)


class GameDetailView(LoginRequiredMixin, View):
    def get(self, request, game_id):
        game = get_object_or_404(Game.objects.select_related("room", "room__owner"),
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
        context["show_game_review"] = is_review_eligible(game)
        return render(request, "chess/game_detail.html", context)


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
                    messages.success(request, "群組已建立，現在可以選擇此群組建立房間。")
                    return redirect("chess:room-create")
            else:
                form.add_error(None, "暫時無法產生群組代碼，請稍後再試。")
        return render(request, self.template_name, {"form": form}, status=400)


class RoomGroupListView(LoginRequiredMixin, View):
    def get(self, request):
        return self.render_groups(request, GroupJoinForm())

    def render_groups(self, request, join_form, status=200):
        keyword = request.GET.get("q", "").strip()
        membership = GroupApplication.objects.filter(
            group=OuterRef("pk"), applicant=request.user, status=GroupApplication.Status.APPROVED,
        )
        groups = RoomGroup.objects.filter(Q(owner=request.user) | Exists(membership)).annotate(
            room_count=Count("rooms", filter=Q(rooms__owner=request.user)),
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
        membership = GroupApplication.objects.filter(
            group=OuterRef("pk"), applicant=request.user, status=GroupApplication.Status.APPROVED,
        )
        group = get_object_or_404(
            RoomGroup.objects.filter(Q(owner=request.user) | Exists(membership)), pk=group_id,
        )
        if group.owner_id != request.user.pk:
            return render(request, "chess/group_member_detail.html", {"group": group})
        pending = group.applications.filter(status=GroupApplication.Status.PENDING).select_related(
            "applicant", "applicant__profile",
        ).order_by("created_at", "pk")
        applications = [
            {"id": application.pk, "name": public_display_name(application.applicant), "created": application.created_at}
            for application in pending
        ]
        return render(request, "chess/group_detail.html", {"group": group, "applications": applications})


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
