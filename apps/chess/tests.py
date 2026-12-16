from unittest.mock import patch

from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.core.cache import cache
from django.urls import reverse
from .forms import GameForm
from .models import Game, Room, RoomGroup, STARTING_FEN


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class RoomListApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.owner = get_user_model().objects.create_user(username='api-owner')
        self.other = get_user_model().objects.create_user(username='api-other')
        self.group = RoomGroup.objects.create(name='Group', owner=self.owner)
        for i in range(12):
            Room.objects.create(name=f'Match {i}', code=f'm{i}', owner=self.owner, group=self.group)
        Room.objects.create(name='Match other', code='other', owner=self.other)

    # spectra-scenario: ajax-list-data / Search and pagination
    def test_authentication_pagination_search_and_boundaries(self):
        url = reverse('chess:room-list-data')
        self.assertEqual(self.client.get(url).status_code, 401)
        self.client.force_login(self.owner)
        data = self.client.get(url, {'q': 'Match', 'page': 2}).json()
        self.assertEqual((data['total'], data['page'], data['page_size'], len(data['items'])), (12, 2, 5, 5))
        self.assertEqual([r['code'] for r in data['items']], ['m6', 'm5', 'm4', 'm3', 'm2'])
        self.assertEqual(self.client.get(url, {'page': 999}).json()['page'], 3)
        self.assertEqual(self.client.get(url, {'q': 'absent'}).json()['page'], 1)
        self.assertEqual(self.client.get(url, {'page': 'bad'}).status_code, 400)
        self.assertEqual(self.client.get(url, {'page': 0}).status_code, 400)

    def test_group_is_scoped_to_owner(self):
        url = reverse('chess:group-room-list-data', args=[self.group.pk])
        self.client.force_login(self.owner)
        data = self.client.get(url).json()
        self.assertEqual((data['total'], data['page_size'], len(data['items'])), (12, 5, 5))
        self.assertEqual(len(self.client.get(url, {'page': 3}).json()['items']), 2)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_room_list_loads_async_ui(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse('chess:room-list'))
        self.assertContains(response, reverse('chess:room-list-data'))
        self.assertContains(response, 'chess/js/room_list.')

    def test_group_room_list_loads_async_ui(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse('chess:group-detail', args=[self.group.pk]))
        self.assertContains(response, reverse('chess:group-room-list-data', args=[self.group.pk]))
        self.assertContains(response, 'data-room-list')


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class DeletionTests(TestCase):
    def setUp(self):
        cache.clear()
        self.owner = get_user_model().objects.create_user(username='delete-owner')
        self.other = get_user_model().objects.create_user(username='delete-other')
        self.group = RoomGroup.objects.create(name='Group', owner=self.owner)
        self.room = Room.objects.create(name='Room', code='delete', owner=self.owner, group=self.group)
        self.game = Game.objects.create(room=self.room)

    # spectra-scenario: room-group-deletion / Confirm a room deletion
    def test_safe_methods_ownership_and_room_access_revocation(self):
        url = reverse('chess:room-delete', args=[self.room.pk])
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(url).status_code, 405)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.post(url).status_code, 200)
        self.assertTrue(Game.objects.filter(pk=self.game.pk).exists())
        self.room.refresh_from_db()
        self.assertIsNotNone(self.room.access_revoked_at)
        self.assertEqual(self.client.get(reverse("chess:room-detail", args=[self.room.pk])).status_code, 404)

    # spectra-scenario: room-group-deletion / Confirm a group deletion
    def test_group_deletion_keeps_rooms(self):
        url = reverse('chess:group-delete', args=[self.group.pk])
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(url).status_code, 200)
        self.room.refresh_from_db()
        self.assertIsNone(self.room.group_id)

    def test_csrf_required(self):
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        self.assertEqual(client.post(reverse('chess:room-delete', args=[self.room.pk])).status_code, 403)

    def test_deletion_controls_and_group_choices(self):
        self.client.force_login(self.owner)
        for url in (reverse('chess:room-list'), reverse('chess:group-detail', args=[self.group.pk])):
            response = self.client.get(url)
            self.assertContains(response, 'data-delete-room')
            self.assertContains(response, 'data-delete-group')
        response = self.client.get(reverse('chess:group-options'))
        self.assertEqual([x['name'] for x in response.json()['items']], ['Group'])

    # spectra-scenario: room-group-deletion / Group room deletion lists only the administrator's rooms in that group
    def test_group_uses_scoped_room_choices_and_deletion_route(self):
        other_group = RoomGroup.objects.create(name="Other group", owner=self.owner)
        Room.objects.create(name="Elsewhere", code="elsewhere", owner=self.owner, group=other_group)
        Room.objects.create(name="In group, other owner", code="other-room", owner=self.other, group=self.group)
        self.client.force_login(self.owner)
        response = self.client.get(reverse("chess:group-detail", args=[self.group.pk]))
        options_url = reverse("chess:group-room-list-data", args=[self.group.pk])
        self.assertContains(response, f'data-room-options="{options_url}"')
        self.assertContains(response, f'data-room-delete="{reverse("chess:group-room-delete", args=[self.group.pk, 0])}"')
        items = self.client.get(options_url, {"page": 1}).json()["items"]
        self.assertEqual([item["id"] for item in items], [self.room.pk])

    # spectra-scenario: room-group-deletion / Group room deletion rejects rooms from other scopes
    def test_group_room_deletion_rejects_rooms_outside_the_current_scope(self):
        other_group = RoomGroup.objects.create(name="Other group", owner=self.owner)
        elsewhere = Room.objects.create(name="Elsewhere", code="elsewhere", owner=self.owner, group=other_group)
        personal = Room.objects.create(name="Personal", code="personal", owner=self.owner)
        other = Room.objects.create(name="Other owner", code="other-room", owner=self.other, group=self.group)
        self.client.force_login(self.owner)
        for room in (elsewhere, personal, other):
            url = reverse("chess:group-room-delete", args=[self.group.pk, room.pk])
            self.assertEqual(self.client.post(url).status_code, 404)
            self.assertTrue(Room.objects.filter(pk=room.pk).exists())

        url = reverse("chess:group-room-delete", args=[self.group.pk, self.room.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url).status_code, 200)
        self.assertTrue(Game.objects.filter(pk=self.game.pk).exists())
        self.assertFalse(Game.objects.visible().filter(pk=self.game.pk).exists())
        self.assertEqual(self.client.post(reverse("chess:room-delete", args=[personal.pk])).status_code, 200)


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class ChessRoomTests(TestCase):
    def setUp(self):
        cache.clear()
        User = get_user_model()
        self.owner = User.objects.create_user(username="owner", password="Test-strong-92745")
        self.other = User.objects.create_user(username="other", password="Test-strong-92745")
        self.room = Room.objects.create(name="Opening practice", code="opening", owner=self.owner)
        self.detail = reverse("chess:room-detail", args=[self.room.pk])
        self.create_game = reverse("chess:game-create", args=[self.room.pk])

    def test_chess_pages_load_static_assets(self):
        self.client.force_login(self.owner)
        game = Game.objects.create(room=self.room, player_color="white")
        workspace = self.client.get(reverse("chess:room-list"))
        detail = self.client.get(reverse("chess:game-detail", args=[game.pk]))
        self.assertContains(workspace, 'chess/css/dark_theme.css', count=1)
        self.assertContains(detail, 'chess/css/game_detail.css', count=1)
        self.assertContains(detail, 'chess/js/game_detail.js', count=1)

    def test_anonymous_must_login(self):
        for url in [reverse("chess:room-list"), reverse("chess:room-create"), self.detail]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertIn("/accounts/login/", response.url)

    def test_other_owner_cannot_read_or_create_games(self):
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(reverse("chess:room-list")), self.room.name)
        self.assertEqual(self.client.get(self.detail).status_code, 404)
        self.assertEqual(self.client.post(self.create_game, {"player_color": "white"}).status_code, 404)
        self.assertEqual(Game.objects.count(), 0)

    def test_room_form_omits_code_and_requires_name(self):
        self.client.force_login(self.owner)
        url = reverse("chess:room-create")
        self.assertNotContains(self.client.get(url), 'name="code"')
        self.assertEqual(self.client.post(url, {"name": ""}).status_code, 400)
        self.assertEqual(Room.objects.count(), 1)

    # spectra-scenario: analysis-room-creation / Server assigns a code to new rooms
    def test_create_room_sets_owner_and_generates_code(self):
        self.client.force_login(self.owner)
        url = reverse("chess:room-create")
        for data in ({"name": "New room"}, {"name": "Another room", "code": self.room.code}):
            with self.subTest(data=data):
                response = self.client.post(url, data)
                self.assertEqual(response.status_code, 302)
                room = Room.objects.get(name=data["name"])
                self.assertEqual(room.owner, self.owner)
                self.assertRegex(room.code, r"^[23456789ABCDEFGHJKMNPQRSTUVWXYZ]{12}$")
                self.assertRedirects(response, reverse("chess:room-detail", args=[room.pk]))
                self.assertContains(self.client.get(response.url), room.code)
        self.room.refresh_from_db()
        self.assertEqual(self.room.code, "opening")

    def test_room_creation_retries_a_code_collision(self):
        self.client.force_login(self.owner)
        generated_code = "23456789ABCD"
        with patch("apps.chess.models._new_code", side_effect=[self.room.code, generated_code]):
            response = self.client.post(reverse("chess:room-create"), {"name": "New room"})
        room = Room.objects.get(code=generated_code)
        self.assertRedirects(response, reverse("chess:room-detail", args=[room.pk]))

    def test_room_creation_reports_exhausted_code_attempts(self):
        self.client.force_login(self.owner)
        with patch("apps.chess.models._new_code", return_value=self.room.code) as generate:
            response = self.client.post(reverse("chess:room-create"), {"name": "New room"})
        self.assertContains(response, "暫時無法產生房間代碼", status_code=400)
        self.assertEqual(generate.call_count, 5)
        self.assertFalse(Room.objects.filter(name="New room").exists())

    def test_game_created_from_starting_position(self):
        self.client.force_login(self.owner)
        response = self.client.post(self.create_game, {"name": "Opening study", "code": "study-1", "player_color": "black"})
        game = self.room.games.get()
        self.assertRedirects(response, reverse("chess:game-detail", args=[game.pk]))
        self.assertEqual(game.player_color, "black")
        self.assertEqual(game.initial_fen, STARTING_FEN)
        self.assertEqual(game.current_fen, STARTING_FEN)
        self.assertEqual(game.status, "ongoing")
        self.assertEqual(game.result, "*")

    def test_game_requires_valid_color(self):
        self.client.force_login(self.owner)
        for color in ["", "invalid"]:
            self.assertEqual(self.client.post(self.create_game, {"player_color": color}).status_code, 400)
        self.assertFalse(Game.objects.exists())
        self.assertEqual(self.client.get(self.create_game).status_code, 405)

    def test_legacy_record_is_not_presented_as_played_chess(self):
        self.client.force_login(self.owner)
        Game.objects.create(room=self.room, status="legacy", player_color="", initial_fen="", current_fen="")
        response = self.client.get(self.detail)
        self.assertContains(response, "尚無棋譜")
        self.assertNotContains(response, "東錢")

    def test_login_preserves_next(self):
        url = reverse("chess:room-create")
        email = "owner@example.com"
        EmailAddress.objects.create(user=self.owner, email=email, verified=True, primary=True)
        response = self.client.get(reverse("account_login"), {"next": url})
        self.assertContains(response, 'name="next"')
        response = self.client.post(reverse("account_login"), {"login": email, "password": "Test-strong-92745", "next": url})
        self.assertRedirects(response, url)

    def test_admin_is_chess_only(self):
        self.owner.is_staff = self.owner.is_superuser = True
        self.owner.save()
        self.client.force_login(self.owner)
        response = self.client.get(reverse("admin:index"))
        self.assertContains(response, "分析房間")
        self.assertContains(response, "西洋棋對局")
        self.assertNotContains(response, "麻將")
        self.assertNotContains(response, "LINE 群組")

    def test_game_board_has_correct_orientation_and_pieces(self):
        self.client.force_login(self.owner)
        for color, first, last in [("white", "a8", "h1"), ("black", "h1", "a8")]:
            game = Game.objects.create(room=self.room, player_color=color)
            response = self.client.get(reverse("chess:game-detail", args=[game.pk]))
            self.assertEqual(response.status_code, 200)
            squares = response.context["squares"]
            self.assertEqual(len(squares), 64)
            self.assertEqual(sum(bool(s["piece"]) for s in squares), 32)
            self.assertEqual(squares[0]["coordinate"], first)
            self.assertEqual(squares[-1]["coordinate"], last)
            self.assertEqual(response.context["side_to_move"], "白方")
            self.assertContains(response, 'id="chess-board"')

    def test_game_board_is_private(self):
        game = Game.objects.create(room=self.room)
        url = reverse("chess:game-detail", args=[game.pk])
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_legacy_game_returns_to_room(self):
        self.client.force_login(self.owner)
        game = Game.objects.create(room=self.room, status="legacy", current_fen="")
        self.assertRedirects(self.client.get(reverse("chess:game-detail", args=[game.pk])), self.detail)

    def test_bad_fen_is_handled_without_crashing(self):
        self.client.force_login(self.owner)
        game = Game.objects.create(room=self.room, current_fen="bad fen")
        response = self.client.get(reverse("chess:game-detail", args=[game.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "目前的局面資料無法顯示")
        self.assertNotContains(response, 'id="chess-board"')

    def test_board_uses_current_fen_not_starting_fen(self):
        self.client.force_login(self.owner)
        game = Game.objects.create(room=self.room, current_fen="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1")
        response = self.client.get(reverse("chess:game-detail", args=[game.pk]))
        squares = {s["coordinate"]: s for s in response.context["squares"]}
        self.assertEqual(squares["e4"]["piece"], "P")
        self.assertEqual(squares["e2"]["piece"], "")
        self.assertEqual(response.context["side_to_move"], "黑方")

    def test_room_links_to_existing_game(self):
        self.client.force_login(self.owner)
        game = Game.objects.create(room=self.room)
        response = self.client.get(self.detail)
        self.assertContains(response, reverse("chess:game-detail", args=[game.pk]))

    def test_legacy_special_rule_defaults_remain_available(self):
        from .models import SpecialRule
        rules = SpecialRule.objects.all()
        self.assertEqual(list(rules.values_list("name", flat=True)), ["王車易位", "兵的升變", "吃過路兵"])

    def test_groups_create_assign_none_and_owner_isolation(self):
        from .models import RoomGroup
        group_url = reverse("chess:group-create")
        self.assertEqual(self.client.get(group_url).status_code, 302)
        self.client.force_login(self.owner)
        response = self.client.post(group_url, {"name": "My study group"})
        group = RoomGroup.objects.get(owner=self.owner)
        self.assertRedirects(response, reverse("chess:group-detail", args=[group.pk]))
        self.assertEqual(self.client.post(group_url, {"name": group.name}).status_code, 400)
        foreign = RoomGroup.objects.create(name="Private foreign group", owner=self.other)
        create = reverse("chess:room-create")
        self.assertNotContains(self.client.get(create), foreign.name)
        for name in ("Grouped A", "Grouped B"):
            self.assertEqual(self.client.post(create, {"name": name, "group": group.pk}).status_code, 302)
        self.assertEqual(group.rooms.count(), 2)
        self.assertEqual(self.client.post(create, {"name": "None"}).status_code, 302)
        self.assertIsNone(Room.objects.get(name="None").group_id)
        self.assertEqual(self.client.post(create, {"name": "Denied", "code": "denied", "group": foreign.pk}).status_code, 400)
        self.assertFalse(Room.objects.filter(name="Denied").exists())
        listing = self.client.get(reverse("chess:room-list-data")).json()["items"]
        self.assertIn("My study group", [room["group_name"] for room in listing])
        self.assertIn(None, [room["group_name"] for room in listing])
        group.delete()
        self.assertEqual(Room.objects.filter(name__startswith="Grouped", group__isnull=True).count(), 2)

    def test_group_list_detail_search_and_access(self):
        from .models import RoomGroup
        own = RoomGroup.objects.create(name="Owned group", owner=self.owner)
        other = RoomGroup.objects.create(name="Foreign group", owner=self.other)
        self.room.group = own
        self.room.save()
        url = reverse("chess:group-list")
        detail = reverse("chess:group-detail", args=[own.pk])
        self.assertEqual(url, "/chess/group/")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.assertEqual(self.client.get(detail).status_code, 302)
        self.client.force_login(self.owner)
        response = self.client.get(url)
        self.assertContains(response, own.name)
        self.assertNotContains(response, other.name)
        self.assertEqual(response.context["groups"][0].room_count, 1)
        self.assertNotContains(self.client.get(url, {"q": "missing"}), own.name)
        response = self.client.get(detail)
        rooms = self.client.get(reverse("chess:group-room-list-data", args=[own.pk])).json()
        self.assertEqual([room["name"] for room in rooms["items"]], [self.room.name])
        self.assertContains(response, "返回我的群組")
        self.assertEqual(self.client.get(reverse("chess:group-detail", args=[other.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("chess:group-detail", args=[999999])).status_code, 404)
        empty = RoomGroup.objects.create(name="Empty", owner=self.owner)
        self.assertEqual(self.client.get(reverse("chess:group-room-list-data", args=[empty.pk])).json()["items"], [])

    def test_game_names_codes_and_search(self):
        self.client.force_login(self.owner)
        data = {"name": "Italian practice", "player_color": "white"}
        self.assertNotIn("code", GameForm().fields)
        for extra in [{}, {"code": "user-chosen-code"}]:
            self.assertEqual(self.client.post(self.create_game, dict(data, **extra)).status_code, 302)
        games = list(self.room.games.all())
        self.assertEqual(len(games), 2)
        self.assertNotEqual(games[0].code, games[1].code)
        for game in games:
            self.assertTrue(game.code)
            self.assertNotEqual(game.code, "user-chosen-code")
            self.assertEqual(game.name, "Italian practice")
        self.assertEqual(self.client.post(self.create_game, dict(data, name="")).status_code, 400)
        for query in ["Italian", games[0].code]:
            self.assertContains(self.client.get(self.detail, {"q": query}), "Italian practice")
        self.assertNotContains(self.client.get(self.detail, {"q": "notfound"}), "Italian practice")
