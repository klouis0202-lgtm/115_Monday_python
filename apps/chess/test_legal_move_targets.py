import json
import re

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Game, Room


class LegalMoveTargetsTest(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="target-player")
        self.client.force_login(self.owner)
        self.room = Room.objects.create(owner=self.owner, name="Targets")

    def game(self, **fields):
        return Game.objects.create(room=self.room, name="Targets", **fields)

    def targets(self, game):
        response = self.client.get(reverse("chess:game-detail", args=[game.pk]))
        self.assertEqual(response.status_code, 200)
        payload = re.search(r'<script id="game-legal-moves" type="application/json">(.*?)</script>',
                            response.content.decode())
        self.assertIsNotNone(payload)
        return json.loads(payload[1])

    # spectra-scenario: legal-move-targets / Select an opening pawn in each mode
    def test_opening_pawn_in_each_mode_and_black_player_turn(self):
        for mode in Game.Mode.values:
            with self.subTest(mode=mode):
                game = self.game(mode=mode, player_color="white")
                self.assertEqual(set(move for move in self.targets(game) if move.startswith("e2")),
                                 {"e2e3", "e2e4"})
        fen = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"
        black = self.game(mode="computer", player_color="black", moves=["e2e4"], current_fen=fen)
        self.assertEqual(set(move for move in self.targets(black) if move.startswith("e7")),
                         {"e7e6", "e7e5"})

    # spectra-scenario: legal-move-targets / Apply special moves and king safety
    def test_special_moves_and_pinned_piece(self):
        cases = (
            ("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1", {"e1c1", "e1g1"}, set()),
            ("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 2", {"e5d6"}, set()),
            ("4k3/P7/8/8/8/8/8/4K3 w - - 0 1", {"a7a8q", "a7a8r", "a7a8b", "a7a8n"}, {"a7a8"}),
            ("k3r3/8/8/8/8/8/4R3/4K3 w - - 0 1", {"e2e8"}, {"e2f2"}),
        )
        for fen, included, excluded in cases:
            with self.subTest(fen=fen):
                targets = set(self.targets(self.game(history_fen=fen, current_fen=fen)))
                self.assertTrue(included <= targets)
                self.assertTrue(excluded.isdisjoint(targets))

    # spectra-scenario: legal-move-targets / No piece can be selected
    def test_no_walkable_moves_for_inactive_or_unreconstructable_positions(self):
        for fields in (
            {"mode": "computer", "player_color": "black"},
            {"status": Game.Status.FINISHED},
            {"moves": ["e2e4"]},
        ):
            with self.subTest(fields=fields):
                self.assertEqual(self.targets(self.game(**fields)), [])

    def test_moves_are_only_rendered_for_the_owner(self):
        game = self.game()
        visitor = get_user_model().objects.create_user(username="target-visitor")
        self.client.force_login(visitor)
        response = self.client.get(reverse("chess:game-detail", args=[game.pk]))
        self.assertNotContains(response, "game-legal-moves", status_code=404)
