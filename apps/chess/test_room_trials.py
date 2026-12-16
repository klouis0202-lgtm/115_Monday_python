from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .challenge_sessions import QUESTION_COUNT
from .models import Challenge, Game, Room, STARTING_FEN


class RoomTrialTest(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.owner = users.create_user(username="trial-room-owner")
        self.other = users.create_user(username="trial-room-visitor")
        self.first = Room.objects.create(name="First room", owner=self.owner)
        self.second = Room.objects.create(name="Second room", owner=self.owner)
        self.client.force_login(self.owner)

    # spectra-scenario: blind-chess-challenges / Switch between games and trials within a room
    def test_room_tabs_keep_the_existing_game_form_separate(self):
        Game.objects.create(name="Game only in this room", room=self.first)
        games = reverse("chess:room-detail", args=[self.first.pk])
        trials = reverse("chess:room-trials", args=[self.first.pk])
        new_trial = reverse("chess:room-trial-create", args=[self.first.pk])
        game_page = self.client.get(games)
        self.assertContains(game_page, trials)
        self.assertContains(game_page, 'id="game-create-form"')
        self.assertContains(game_page, "Game only in this room")
        trial_page = self.client.get(trials)
        self.assertContains(trial_page, games)
        self.assertContains(trial_page, new_trial)
        self.assertNotContains(trial_page, 'id="game-create-form"')
        self.assertNotContains(trial_page, "Game only in this room")
        create = self.client.get(new_trial)
        self.assertContains(create, trials)
        self.assertNotContains(create, 'id="game-create-form"')

    # spectra-scenario: blind-chess-challenges / Start or resume a trial from a room
    def test_room_trial_creation_resume_and_permissions(self):
        solution = [{"move": "e2e4", "line": ["e2e4"], "evaluation": {"kind": "cp", "cp": 35}}]
        ready = [
            SimpleNamespace(position_key=str(index), analysis=SimpleNamespace(
                history_fen=STARTING_FEN, history_moves=[], result=solution,
            )) for index in range(QUESTION_COUNT)
        ]
        global_trial = Challenge.objects.create(host=self.owner, scoring_version="1")
        new_first = reverse("chess:room-trial-create", args=[self.first.pk])
        new_second = reverse("chess:room-trial-create", args=[self.second.pk])
        with patch("apps.chess.challenge_sessions.ready_positions", return_value=ready):
            first = self.client.post(new_first).url
            self.assertEqual(self.client.post(new_first).url, first)
            second = self.client.post(new_second).url
        self.assertNotEqual(first, second)
        self.assertEqual(self.client.post(reverse("chess:challenge-start")).url,
                         reverse("chess:challenge-play", args=[global_trial.public_id]))
        first_tab = reverse("chess:room-trials", args=[self.first.pk])
        self.assertContains(self.client.get(first_tab), first)
        self.assertNotContains(self.client.get(first_tab), second)
        self.assertContains(self.client.get(first), first_tab)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(first_tab).status_code, 404)
        self.assertEqual(self.client.get(new_first).status_code, 404)
        self.assertEqual(self.client.post(new_first).status_code, 404)
        self.assertEqual(self.client.get(first).status_code, 404)
        self.client.force_login(self.owner)
        self.first.delete()
        self.assertEqual(self.client.get(first).status_code, 200)
