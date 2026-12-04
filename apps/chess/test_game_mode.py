from django.test import SimpleTestCase
from .forms import GameForm


class GameModeTest(SimpleTestCase):
    def test_computer_black_disabled(self):
        form = GameForm(data={"name": "demo", "player_color": "white", "mode": "computer_black"})
        self.assertIn("mode", form.errors)
        self.assertIn("電腦控制黑方", str(form["mode"]))
