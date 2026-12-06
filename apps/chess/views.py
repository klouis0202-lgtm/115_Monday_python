from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.core.paginator import Paginator
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View
from django.views.decorators.http import require_POST

from apps.accounts.display_names import public_display_name

from .forms import GameForm, RoomForm, RoomGroupForm
from .models import Game, Room, RoomGroup
from .board import board_context
from .room_cache import invalidate_room_lists, room_list_key, room_list_version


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
        context["show_game_review"] = (
            settings.CHESS_GAME_REVIEW_ENABLED and game.mode == Game.Mode.COMPUTER
            and game.status == Game.Status.FINISHED
        )
        return render(request, "chess/game_detail.html", context)


class RoomGroupCreateView(LoginRequiredMixin, View):
    template_name = "chess/group_form.html"

    def get(self, request):
        return render(request, self.template_name, {"form": RoomGroupForm()})

    def post(self, request):
        form = RoomGroupForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    group = form.save(commit=False)
                    group.owner = request.user
                    group.save()
            except IntegrityError:
                form.add_error("name", "你已建立同名群組，請使用其他名稱。")
            else:
                messages.success(request, "群組已建立，現在可以選擇此群組建立房間。")
                return redirect("chess:room-create")
        return render(request, self.template_name, {"form": form}, status=400)


class RoomGroupListView(LoginRequiredMixin, View):
    def get(self, request):
        from django.db.models import Count, Q
        keyword = request.GET.get("q", "").strip()
        groups = RoomGroup.objects.filter(owner=request.user).annotate(
            room_count=Count("rooms", filter=Q(rooms__owner=request.user)))
        if keyword:
            groups = groups.filter(name__icontains=keyword)
        return render(request, "chess/group_list.html", {"groups": groups, "keyword": keyword})


class RoomGroupDetailView(LoginRequiredMixin, View):
    def get(self, request, group_id):
        group = get_object_or_404(RoomGroup, pk=group_id, owner=request.user)
        return render(request, "chess/group_detail.html", {"group": group})
