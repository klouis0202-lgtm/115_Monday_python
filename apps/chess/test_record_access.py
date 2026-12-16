import re
from datetime import UTC, date, datetime
from unittest.mock import patch

import chess
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .challenge_pool import finished_games
from .models import (
    Challenge, ChallengeAnswer, ChallengeQuestion, Game, GameReview, GroupApplication, GroupGameShare, Room, RoomGroup,
)


class RecordAccessTests(TestCase):
    def test_visible_queries_preserve_and_exclude_revoked_records(self):
        owner = get_user_model().objects.create_user(username="record-owner")
        room = Room.objects.create(name="Room", owner=owner)
        game = Game.objects.create(name="Game", room=room)
        self.assertTrue(Room.objects.visible().filter(pk=room.pk).exists())
        self.assertTrue(Game.objects.visible().filter(pk=game.pk).exists())

        Room.objects.filter(pk=room.pk).update(access_revoked_at=timezone.now())
        self.assertFalse(Room.objects.visible().filter(pk=room.pk).exists())
        self.assertFalse(Game.objects.visible().filter(pk=game.pk).exists())
        self.assertTrue(Game.objects.filter(pk=game.pk, room=room).exists())

        Room.objects.filter(pk=room.pk).update(access_revoked_at=None)
        Game.objects.filter(pk=game.pk).update(access_revoked_at=timezone.now())
        self.assertFalse(Game.objects.visible().filter(pk=game.pk).exists())
        self.assertTrue(Game.objects.filter(pk=game.pk).exists())


class GameRevocationTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="game-owner")
        self.client.force_login(self.owner)
        self.room = Room.objects.create(name="Room", owner=self.owner)
        self.game = Game.objects.create(
            name="King's Gambit", code="KG123", room=self.room, access_revoked_at=timezone.now(),
        )

    # spectra-scenario: game-visibility / A deleted game cannot be found by name or code
    def test_room_search_and_form_error_hide_revoked_games(self):
        other = Game.objects.create(name="King's Indian", room=self.room)
        url = reverse("chess:room-detail", args=[self.room.pk])
        for query in ("", "King's", "King's Gambit", "KG123", "KG"):
            with self.subTest(query=query):
                response = self.client.get(url, {"q": query})
                self.assertNotIn(self.game, response.context["games"])
                self.assertEqual(other in response.context["games"], query in ("", "King's"))
        response = self.client.post(reverse("chess:game-create", args=[self.room.pk]))
        self.assertEqual(list(response.context["games"]), [other])

    # spectra-scenario: game-visibility / Old private links and requests are denied
    def test_direct_private_requests_deny_access(self):
        for route in ("game-detail", "game-replay", "game-review"):
            with self.subTest(route=route):
                self.assertEqual(self.client.get(reverse(f"chess:{route}", args=[self.game.pk])).status_code, 404)
        for route in ("game-move", "game-claim-draw", "game-engine-start", "game-engine-lease",
                      "game-engine-analysis", "game-computer-move", "game-review"):
            with self.subTest(route=route):
                response = self.client.post(
                    reverse(f"chess:{route}", args=[self.game.pk]),
                    {"move": "e2e4", "fen": self.game.current_fen}, content_type="application/json",
                )
                self.assertEqual(response.status_code, 404)
        self.assertFalse(self.game.reviews.exists())

    # spectra-scenario: game-visibility / A concurrent write reaches the game after deletion commits
    def test_computer_move_cannot_save_after_revocation_during_search(self):
        self.game.access_revoked_at = None
        self.game.mode = Game.Mode.COMPUTER
        self.game.player_color = Game.Color.BLACK
        self.game.save()
        session = self.client.session
        session["engine_leases"] = {"token": self.game.pk}
        session.save()

        def play(*args):
            Game.objects.filter(pk=self.game.pk).update(access_revoked_at=timezone.now())
            return chess.Move.from_uci("e2e4")

        with patch("apps.chess.gameplay.manager.play", side_effect=play):
            response = self.client.post(
                reverse("chess:game-computer-move", args=[self.game.pk]),
                {"token": "token", "fen": self.game.current_fen}, content_type="application/json",
            )
        self.assertEqual(response.status_code, 404)
        self.game.refresh_from_db()
        self.assertEqual(self.game.moves, [])

    # spectra-scenario: game-visibility / Delete a game and retry the same request
    # spectra-scenario: game-visibility / Cancel a game deletion
    def test_owner_can_confirm_or_cancel_and_retry_game_deletion(self):
        room_url = reverse("chess:room-detail", args=[self.room.pk])
        for status in Game.Status.values:
            game = Game.objects.create(room=self.room, status=status, moves=["e2e4"])
            review = GameReview.objects.create(game=game, fingerprint="a")
            url = reverse("chess:game-delete", args=[game.pk])
            self.assertContains(self.client.get(room_url), url)
            self.assertContains(self.client.get(url), room_url)
            game.refresh_from_db()
            self.assertIsNone(game.access_revoked_at)
            self.assertRedirects(self.client.post(url), room_url)
            game.refresh_from_db()
            revoked_at = game.access_revoked_at
            self.assertIsNotNone(revoked_at)
            self.assertRedirects(self.client.post(url), room_url)
            game.refresh_from_db()
            self.assertEqual(game.access_revoked_at, revoked_at)
            self.assertEqual(game.moves, ["e2e4"])
            self.assertTrue(GameReview.objects.filter(pk=review.pk).exists())

    # spectra-scenario: game-visibility / Reject an unauthorized deletion
    def test_game_delete_requires_owner_and_csrf(self):
        game = Game.objects.create(room=self.room)
        url = reverse("chess:game-delete", args=[game.pk])
        guarded = Client(enforce_csrf_checks=True)
        guarded.force_login(self.owner)
        self.assertEqual(guarded.post(url).status_code, 403)
        self.client.force_login(get_user_model().objects.create_user(username="other"))
        self.assertEqual(self.client.post(url).status_code, 404)
        game.refresh_from_db()
        self.assertIsNone(game.access_revoked_at)


class RecordListTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="listing-owner")
        self.group = RoomGroup.objects.create(name="Group", owner=self.owner)
        self.room = Room.objects.create(name="Main room", owner=self.owner, group=self.group)
        self.client.force_login(self.owner)

    def test_trial_lists_keep_delete_in_closed_management_disclosure(self):
        personal = Challenge.objects.create(host=self.owner, scoring_version="1")
        in_room = Challenge.objects.create(host=self.owner, room=self.room, scoring_version="1")
        multiplayer = Challenge.objects.create(
            host=self.owner, group=self.group, name="Group trial", reveal_at=timezone.now(), scoring_version="1",
        )
        group_url = reverse("chess:challenge-group", args=[self.group.pk])
        for page, trial in (
            (reverse("chess:challenge-home"), personal),
            (reverse("chess:room-trials", args=[self.room.pk]), in_room),
            (group_url, multiplayer),
        ):
            with self.subTest(page=page):
                response = self.client.get(page)
                play = reverse("chess:challenge-play", args=[trial.public_id])
                delete = reverse("chess:challenge-delete", args=[trial.public_id])
                self.assertContains(response, f'href="{play}"')
                self.assertContains(response, f'href="{delete}"', count=1)
                self.assertRegex(
                    response.content.decode(),
                    rf'<details class="trial-management">\s*<summary>[^<]+</summary>\s*'
                    rf'<a href="{re.escape(delete)}">[^<]+</a>\s*</details>',
                )

        participant = get_user_model().objects.create_user(username="listing-participant")
        GroupApplication.objects.create(group=self.group, applicant=participant, status=GroupApplication.Status.APPROVED)
        self.client.force_login(participant)
        group_page = self.client.get(group_url)
        self.assertContains(group_page, reverse("chess:challenge-play", args=[multiplayer.public_id]))
        self.assertNotContains(group_page, reverse("chess:challenge-delete", args=[multiplayer.public_id]))

    # spectra-scenario: game-visibility / Search the same date across game modes
    # spectra-scenario: group-shared-games / Find shared games by game date
    def test_game_and_shared_lists_filter_dates_and_render_timestamps(self):
        selected_date = date(2026, 12, 16)
        created = datetime(2026, 12, 15, 16, 30, tzinfo=UTC)
        games = [
            Game.objects.create(
                room=self.room, name=f"Match {mode}", date=selected_date, mode=mode, status=Game.Status.FINISHED,
            )
            for mode in Game.Mode.values
        ]
        Game.objects.filter(pk__in=[game.pk for game in games]).update(created_at=created)
        other = Game.objects.create(room=self.room, name="Match yesterday", date=date(2026, 12, 15),
                                    status=Game.Status.FINISHED)
        for game in [*games, other]:
            GroupGameShare.objects.create(game=game, group=self.group, sharer=self.owner)
        room_url = reverse("chess:room-detail", args=[self.room.pk])
        shared_url = reverse("chess:group-shared-games", args=[self.group.pk])
        for url in (room_url, shared_url):
            response = self.client.get(url, {"date": selected_date.isoformat()})
            for game in games:
                self.assertContains(response, game.name)
            self.assertNotContains(response, other.name)
            self.assertContains(response, "2026/12/16 00:30")
            self.assertTrue(self.client.get(url, {"date": "2026-02-30"}).context["date_filter"].errors)
        response = self.client.get(room_url, {"date": selected_date.isoformat(), "q": "both"})
        self.assertEqual([game.mode for game in response.context["games"]], [Game.Mode.BOTH])

    # spectra-scenario: blind-chess-challenges / Find a trial on its Taipei creation date
    def test_trial_lists_filter_by_taipei_date(self):
        solo = Challenge.objects.create(host=self.owner, room=self.room, scoring_version="1")
        group = Challenge.objects.create(host=self.owner, group=self.group, name="Group trial",
                                         reveal_at=timezone.now(), scoring_version="1")
        question = ChallengeQuestion.objects.create(
            challenge=group, number=1, position_key="1", history_fen=chess.STARTING_FEN, history_moves=[], solution=[],
        )
        ChallengeAnswer.objects.create(question=question, player=self.owner, move="e2e4")
        Challenge.objects.filter(pk__in=[solo.pk, group.pk]).update(
            created_at=datetime(2026, 12, 15, 16, 30, tzinfo=UTC),
        )
        for route, args, context_key, expected in (
            ("room-trials", [self.room.pk], "trials", solo),
            ("challenge-home", [], "challenges", solo),
            ("challenge-home", [], "group_history", group),
            ("challenge-group", [self.group.pk], "challenges", group),
        ):
            with self.subTest(route=route, context_key=context_key):
                url = reverse(f"chess:{route}", args=args)
                match = self.client.get(url, {"date": "2026-12-16"})
                self.assertEqual(list(match.context[context_key]), [expected])
                self.assertContains(match, "2026/12/16 00:30")
                self.assertFalse(list(self.client.get(url, {"date": "2026-12-15"}).context[context_key]))

    # spectra-scenario: room-group-deletion / Confirm a room deletion
    def test_room_deletion_hides_retained_game_share_and_trial(self):
        trial = Challenge.objects.create(host=self.owner, room=self.room, scoring_version="1")
        game = Game.objects.create(room=self.room, status=Game.Status.FINISHED)
        review = GameReview.objects.create(game=game, fingerprint="a")
        share = GroupGameShare.objects.create(game=game, group=self.group, sharer=self.owner)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.post(reverse("chess:room-delete", args=[self.room.pk])).status_code, 200)
        self.assertTrue(Challenge.objects.filter(pk=trial.pk, room=self.room).exists())
        self.assertTrue(GameReview.objects.filter(pk=review.pk).exists())
        self.assertTrue(GroupGameShare.objects.filter(pk=share.pk).exists())
        self.assertIn(game, finished_games())
        for route, args in (
            ("room-trials", [self.room.pk]), ("room-trial-create", [self.room.pk]),
            ("game-detail", [game.pk]), ("game-replay", [game.pk]), ("game-review", [game.pk]),
            ("group-game-replay", [self.group.pk, share.pk]), ("group-game-review", [self.group.pk, share.pk]),
            ("challenge-play", [trial.public_id]),
        ):
            with self.subTest(route=route):
                self.assertEqual(self.client.get(reverse(f"chess:{route}", args=args)).status_code, 404)
        self.assertNotIn(trial, self.client.get(reverse("chess:challenge-home")).context["challenges"])
        self.assertEqual(self.client.get(reverse("chess:room-list-data"), {"q": "Main"}).json()["items"], [])
        self.assertEqual(self.client.get(reverse("chess:group-room-list-data", args=[self.group.pk])).json()["items"], [])

    # spectra-scenario: blind-chess-challenges / Host permanently deletes a trial
    # spectra-scenario: blind-chess-challenges / A participant cannot delete the host's trial
    def test_trial_host_can_permanently_delete_group_trial(self):
        trial = Challenge.objects.create(host=self.owner, group=self.group, name="Trial",
                                         reveal_at=timezone.now(), scoring_version="1")
        question = ChallengeQuestion.objects.create(
            challenge=trial, number=1, position_key="1", history_fen=chess.STARTING_FEN, history_moves=[], solution=[],
        )
        participant = get_user_model().objects.create_user(username="participant")
        GroupApplication.objects.create(group=self.group, applicant=participant, status=GroupApplication.Status.APPROVED)
        answer = ChallengeAnswer.objects.create(question=question, player=participant, move="e2e4", score=1, feedback={})
        args = [trial.public_id]
        url = reverse("chess:challenge-delete", args=args)
        self.client.force_login(participant)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(url), trial.name)
        self.assertTrue(Challenge.objects.filter(pk=trial.pk).exists())
        guarded = Client(enforce_csrf_checks=True)
        guarded.force_login(self.owner)
        self.assertEqual(guarded.post(url).status_code, 403)
        self.assertRedirects(self.client.post(url), reverse("chess:challenge-group", args=[self.group.pk]))
        self.assertFalse(Challenge.objects.filter(pk=trial.pk).exists())
        self.assertFalse(ChallengeQuestion.objects.filter(pk=question.pk).exists())
        self.assertFalse(ChallengeAnswer.objects.filter(pk=answer.pk).exists())
        self.client.force_login(participant)
        self.assertEqual(self.client.get(reverse("chess:challenge-play", args=args)).status_code, 404)
        self.assertEqual(self.client.get(reverse("chess:challenge-history", args=args)).status_code, 404)
        self.assertEqual(self.client.post(reverse("chess:challenge-answer", args=[*args, 1])).status_code, 404)

    # spectra-scenario: blind-chess-challenges / Host permanently deletes a trial
    def test_host_can_delete_a_room_trial_without_affecting_other_trials(self):
        trial = Challenge.objects.create(host=self.owner, room=self.room, scoring_version="1")
        other = Challenge.objects.create(host=self.owner, room=self.room, scoring_version="1")
        url = reverse("chess:challenge-delete", args=[trial.public_id])
        room_url = reverse("chess:room-trials", args=[self.room.pk])
        self.assertContains(self.client.get(room_url), url)
        self.assertRedirects(self.client.post(url), room_url)
        self.assertFalse(Challenge.objects.filter(pk=trial.pk).exists())
        self.assertEqual(list(self.client.get(room_url).context["trials"]), [other])
