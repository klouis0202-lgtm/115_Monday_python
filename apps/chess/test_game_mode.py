from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from .models import Room


class GameModeTest(TestCase):
    def setUp(self):
        owner = get_user_model().objects.create_user(username="player")
        self.client.force_login(owner)
        self.room = Room.objects.create(owner=owner, name="Match room", code="match-room")
        self.create_url = reverse("chess:game-create", args=[self.room.pk])

    def create(self, **fields):
        return self.client.post(self.create_url, {"name": "Match", "player_color": "white"} | fields)

    # spectra-scenario: two-sided-chess-play / Create a computer game
    def test_create_computer_games_with_default_and_selected_strengths(self):
        for color, fields, strength in (
            ("white", {}, "beginner"),
            ("black", {"computer_strength": "intermediate"}, "intermediate"),
            ("white", {"computer_strength": "maximum"}, "maximum"),
        ):
            with self.subTest(color=color, strength=strength):
                response = self.create(mode="computer", player_color=color, **fields)
                self.assertEqual(response.status_code, 302)
                game = self.room.games.latest("pk")
                self.assertEqual((game.mode, game.player_color, game.computer_strength), ("computer", color, strength))

    # spectra-scenario: two-sided-chess-play / Unsupported mode submitted
    def test_invalid_mode_and_strength_create_no_game(self):
        for fields in ({"mode": "computer_black"}, {"mode": "computer", "computer_strength": "expert"}):
            with self.subTest(fields=fields):
                self.assertEqual(self.create(**fields).status_code, 400)
                self.assertFalse(self.room.games.exists())

    def test_two_sided_mode_has_no_strength(self):
        self.assertEqual(self.create(mode="both", computer_strength="maximum").status_code, 302)
        game = self.room.games.get()
        self.assertIsNone(game.computer_strength)
        room_url = reverse("chess:room-detail", args=[self.room.pk])
        self.assertContains(self.client.get(room_url), '<fieldset id="computer-strength" hidden')

    # spectra-scenario: two-sided-chess-play / Create a game for manual play
    def test_manual_mode_saves_viewpoint_without_engine_strength(self):
        response = self.create(mode="manual", player_color="black", computer_strength="maximum")
        self.assertEqual(response.status_code, 302)
        game = self.room.games.get()
        self.assertEqual((game.mode, game.player_color, game.computer_strength), ("manual", "black", None))

    def test_missing_mode_preserves_default(self):
        self.assertEqual(self.create().status_code, 302)
        self.assertEqual(self.room.games.get().mode, "both")

    # spectra-scenario: two-sided-chess-play / Create a game for manual play
    def test_manual_game_uses_selected_viewpoint_and_can_play_both_sides(self):
        room_url = reverse("chess:room-detail", args=[self.room.pk])
        self.assertContains(self.client.get(room_url), 'value="manual"')
        self.assertEqual(self.create(mode="manual", player_color="black").status_code, 302)
        game = self.room.games.get()
        self.assertIsNone(game.computer_strength)
        page = self.client.get(reverse("chess:game-detail", args=[game.pk]))
        self.assertContains(page, 'data-orientation="black"')
        self.assertContains(page, 'data-move-url=')
        self.assertNotContains(page, 'data-engine-start=')
        self.assertNotContains(page, 'data-engine-lease=')
        self.assertNotContains(page, 'data-engine-analysis=')
        self.assertNotContains(page, 'id="engine-status"')
        move_url = reverse("chess:game-move", args=[game.pk])
        for move in ("e2e4", "e7e5"):
            response = self.client.post(move_url, {"move": move, "fen": game.current_fen}, content_type="application/json")
            self.assertEqual(response.status_code, 200)
            game.refresh_from_db()
        self.assertEqual(game.moves, ["e2e4", "e7e5"])

    def test_invalid_manual_form_labels_the_color_as_a_board_viewpoint(self):
        response = self.create(mode="manual", name="")
        self.assertContains(response, '<legend id="game-color-label">棋盤視角</legend>', status_code=400)
        self.assertContains(response, '<fieldset id="computer-strength" hidden disabled', status_code=400)


class GameModeMigrationTest(TransactionTestCase):
    def test_migration_preserves_both_existing_modes_and_their_settings(self):
        old_target = [("chess", "0022_groupgameshare")]
        executor = MigrationExecutor(connection)
        leaf_nodes = executor.loader.graph.leaf_nodes()
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(leaf_nodes))
        executor.migrate(old_target)
        old_apps = executor.loader.project_state(old_target).apps
        user = get_user_model().objects.create_user(username="migration-player")
        room = old_apps.get_model("chess", "Room").objects.create(owner_id=user.pk, name="Existing")
        games = old_apps.get_model("chess", "Game").objects
        both = games.create(room=room, mode="both", player_color="white")
        computer = games.create(room=room, mode="computer", player_color="black", computer_strength="maximum")

        new_target = [("chess", "0023_game_mode_choices")]
        executor = MigrationExecutor(connection)
        executor.migrate(new_target)
        new_games = executor.loader.project_state(new_target).apps.get_model("chess", "Game").objects
        self.assertEqual(new_games.values_list("mode", "player_color", "computer_strength").get(pk=both.pk),
                         ("both", "white", None))
        self.assertEqual(new_games.values_list("mode", "player_color", "computer_strength").get(pk=computer.pk),
                         ("computer", "black", "maximum"))
