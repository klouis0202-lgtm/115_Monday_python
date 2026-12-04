from django.contrib.auth import get_user_model
from django.test import TestCase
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
