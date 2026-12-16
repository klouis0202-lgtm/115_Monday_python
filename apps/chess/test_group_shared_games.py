import json
import re
from datetime import timedelta
from unittest.mock import patch

import chess
from django.contrib.auth import get_user_model
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils.timezone import localtime, now

from apps.accounts.models import UserProfile

from .models import Game, GameReview, GroupApplication, GroupGameShare, Room, RoomGroup
from .review import review_fingerprint


class GroupGameShareModelTests(TestCase):
    # spectra-scenario: group-shared-games / Membership or source ceases to exist
    def test_share_is_unique_and_follows_each_source_on_delete(self):
        owner = get_user_model().objects.create_user(username="sharer")
        room = Room.objects.create(name="Private room", owner=owner)
        game = Game.objects.create(room=room, status=Game.Status.FINISHED)
        group_a = RoomGroup.objects.create(name="A", owner=owner)
        group_b = RoomGroup.objects.create(name="B", owner=owner)
        group_c = RoomGroup.objects.create(name="C", owner=owner)
        for group in (group_a, group_b, group_c):
            GroupGameShare.objects.create(game=game, group=group, sharer=owner)
        with self.assertRaises(IntegrityError), transaction.atomic():
            GroupGameShare.objects.create(game=game, group=group_a, sharer=owner)
        group_a.delete()
        self.assertEqual(GroupGameShare.objects.filter(game=game).count(), 2)
        room.delete()
        self.assertFalse(GroupGameShare.objects.exists())
        self.assertTrue(RoomGroup.objects.filter(pk=group_b.pk).exists())


class GroupGameShareMigrationTests(TransactionTestCase):
    def test_upgrade_keeps_existing_games_without_implicitly_sharing_them(self):
        old_target = [("chess", "0021_generate_room_codes")]
        executor = MigrationExecutor(connection)
        leaf_nodes = executor.loader.graph.leaf_nodes()
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(leaf_nodes))
        executor.migrate(old_target)
        old_apps = executor.loader.project_state(old_target).apps
        user = get_user_model().objects.create_user(username="existing-player")
        room = old_apps.get_model("chess", "Room").objects.create(owner_id=user.pk, name="Existing")
        game = old_apps.get_model("chess", "Game").objects.create(room=room, status="finished")

        new_target = [("chess", "0022_groupgameshare")]
        executor = MigrationExecutor(connection)
        executor.migrate(new_target)
        new_apps = executor.loader.project_state(new_target).apps
        self.assertTrue(new_apps.get_model("chess", "Game").objects.filter(pk=game.pk).exists())
        self.assertFalse(new_apps.get_model("chess", "GroupGameShare").objects.exists())


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class GroupGameShareTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.sharer = users.create_user(username="private-owner", email="owner@example.com")
        UserProfile.objects.create(user=cls.sharer, display_name="Public player")
        cls.member = users.create_user(username="member")
        cls.admin = users.create_user(username="admin")
        cls.outside = users.create_user(username="outsider")
        cls.group_a = RoomGroup.objects.create(name="A", owner=cls.admin)
        cls.group_b = RoomGroup.objects.create(name="B", owner=cls.sharer)
        cls.foreign = RoomGroup.objects.create(name="Other", owner=cls.outside)
        for user in (cls.sharer, cls.member):
            GroupApplication.objects.create(
                group=cls.group_a, applicant=user, status=GroupApplication.Status.APPROVED,
            )
        cls.room = Room.objects.create(owner=cls.sharer, name="Private room")
        cls.game = Game.objects.create(
            room=cls.room, name="Shared game", status=Game.Status.FINISHED, result=Game.Result.DRAW,
        )

    def setUp(self):
        self.client.force_login(self.sharer)

    def share_url(self, game=None):
        return reverse("chess:game-share", args=[(game or self.game).pk])

    def list_url(self, group=None):
        return reverse("chess:group-shared-games", args=[(group or self.group_a).pk])

    def create_share(self, group=None, game=None):
        return GroupGameShare.objects.create(group=group or self.group_a, game=game or self.game, sharer=self.sharer)

    def withdraw_url(self, share):
        return reverse("chess:group-game-withdraw", args=[share.group_id, share.pk])

    def replay_url(self, share, group=None):
        return reverse("chess:group-game-replay", args=[group.pk if group else share.group_id, share.pk])

    def review_url(self, share, group=None):
        return reverse("chess:group-game-review", args=[group.pk if group else share.group_id, share.pk])

    # spectra-scenario: group-shared-games / Share a game with a selected group
    def test_owner_shares_personal_game_with_selected_groups_once_each(self):
        url = self.share_url()
        page = self.client.get(reverse("chess:game-detail", args=[self.game.pk]))
        self.assertContains(page, f'action="{url}"')
        self.assertContains(page, f'value="{self.group_a.pk}"')
        self.assertNotContains(page, f'value="{self.foreign.pk}"')
        for group in (self.group_a, self.group_a, self.group_b):
            self.assertEqual(self.client.post(url, {"group": group.pk}).status_code, 302)
        self.assertCountEqual(
            GroupGameShare.objects.filter(game=self.game).values_list("group_id", "sharer_id"),
            [(self.group_a.pk, self.sharer.pk), (self.group_b.pk, self.sharer.pk)],
        )

    # spectra-scenario: group-shared-games / Reject an ineligible share
    def test_share_rechecks_ownership_group_eligibility_and_finished_status(self):
        for status in (Game.Status.ONGOING, Game.Status.LEGACY):
            game = Game.objects.create(room=self.room, status=status)
            self.assertEqual(self.client.post(self.share_url(game), {"group": self.group_a.pk}).status_code, 404)
        self.assertEqual(self.client.post(self.share_url(), {"group": self.foreign.pk}).status_code, 404)
        self.assertEqual(self.client.post(self.share_url(), {"group": "invalid"}).status_code, 404)
        self.client.force_login(self.member)
        self.assertEqual(self.client.post(self.share_url(), {"group": self.group_a.pk}).status_code, 404)
        self.assertFalse(GroupGameShare.objects.exists())

    def test_share_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.sharer)
        self.assertEqual(client.post(self.share_url(), {"group": self.group_a.pk}).status_code, 403)
        self.assertFalse(GroupGameShare.objects.exists())

    # spectra-scenario: group-shared-games / Share a game with a selected group
    def test_shared_list_is_group_scoped_paginated_and_keeps_rooms_private(self):
        share = self.create_share()
        Room.objects.create(owner=self.sharer, group=self.group_a, name="Private grouped room")
        self.assertContains(
            self.client.get(reverse("chess:group-detail", args=[self.group_a.pk])), f'href="{self.list_url()}"',
        )
        self.assertNotContains(self.client.get(self.list_url(self.group_b)), self.game.name)

        for index in range(10):
            game = Game.objects.create(room=self.room, name=f"Game {index}", status=Game.Status.FINISHED)
            self.create_share(game=game)
        for player in (self.member, self.admin):
            self.client.force_login(player)
            first_page = self.client.get(self.list_url())
            self.assertContains(first_page, "Game 9")
            self.assertNotContains(first_page, self.game.name)
            self.assertIn("no-store", first_page.headers["Cache-Control"])
            second_page = self.client.get(self.list_url(), {"page": 2})
            self.assertContains(second_page, self.game.name)
            self.assertContains(second_page, self.game.get_result_display())
            self.assertContains(second_page, "Public player")
            self.assertContains(second_page, localtime(share.created_at).strftime("%Y/%m/%d"))
            self.assertNotContains(second_page, self.sharer.email)
            self.assertNotContains(second_page, self.sharer.username)
            self.assertNotContains(second_page, self.room.name)
            room_list = reverse("chess:group-room-list-data", args=[self.group_a.pk])
            self.assertEqual(self.client.get(room_list).json()["items"], [])

    # spectra-scenario: group-shared-games / Reject an unauthorized shared read
    def test_shared_list_requires_current_approval(self):
        self.create_share()
        self.client.force_login(self.outside)
        self.assertEqual(self.client.get(self.list_url()).status_code, 404)
        for status in (GroupApplication.Status.PENDING, GroupApplication.Status.REJECTED, GroupApplication.Status.REMOVED):
            GroupApplication.objects.create(group=self.group_a, applicant=self.outside, status=status)
            self.assertEqual(self.client.get(self.list_url()).status_code, 404)
            GroupApplication.objects.filter(group=self.group_a, applicant=self.outside).delete()
        self.client.logout()
        self.assertEqual(self.client.get(self.list_url()).status_code, 302)

    # spectra-scenario: group-shared-games / Withdraw and share again
    def test_only_sharer_withdraws_one_share_and_old_request_cannot_delete_replacement(self):
        first = self.create_share()
        other_group = self.create_share(group=self.group_b)
        review = GameReview.objects.create(game=self.game, fingerprint="saved")
        url = self.withdraw_url(first)
        for viewer in (self.member, self.admin):
            self.client.force_login(viewer)
            self.assertNotContains(self.client.get(self.list_url()), f'action="{url}"')
            self.assertEqual(self.client.post(url).status_code, 404)

        self.client.force_login(self.sharer)
        self.assertContains(self.client.get(self.list_url()), f'action="{url}"')
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.sharer)
        self.assertEqual(csrf_client.post(url).status_code, 403)
        self.assertRedirects(self.client.post(url), self.list_url())
        self.assertNotContains(self.client.get(self.list_url()), self.game.name)
        self.assertTrue(GameReview.objects.filter(pk=review.pk, game=self.game).exists())
        self.assertTrue(GroupGameShare.objects.filter(pk=other_group.pk).exists())
        self.assertEqual(self.client.post(self.share_url(), {"group": self.group_a.pk}).status_code, 302)
        replacement = GroupGameShare.objects.get(group=self.group_a, game=self.game)
        self.assertNotEqual(first.pk, replacement.pk)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.assertTrue(GroupGameShare.objects.filter(pk=replacement.pk).exists())

    # spectra-scenario: group-shared-games / Membership or source ceases to exist
    def test_member_removal_withdraws_only_their_shares_in_that_group(self):
        removed_share = self.create_share()
        different_group_share = self.create_share(group=self.group_b)
        admin_room = Room.objects.create(owner=self.admin, name="Admin room")
        admin_game = Game.objects.create(room=admin_room, status=Game.Status.FINISHED)
        admin_share = GroupGameShare.objects.create(group=self.group_a, game=admin_game, sharer=self.admin)
        membership = GroupApplication.objects.get(group=self.group_a, applicant=self.sharer)

        self.client.force_login(self.admin)
        remove_url = reverse("chess:group-member-remove", args=[self.group_a.pk, membership.pk])
        self.assertEqual(self.client.post(remove_url).status_code, 302)
        self.assertFalse(GroupGameShare.objects.filter(pk=removed_share.pk).exists())
        self.assertCountEqual(GroupGameShare.objects.values_list("pk", flat=True), [different_group_share.pk, admin_share.pk])
        self.assertTrue(Game.objects.filter(pk=self.game.pk, room=self.room).exists())
        self.client.force_login(self.sharer)
        self.assertEqual(self.client.get(self.list_url()).status_code, 404)
        GroupApplication.objects.create(group=self.group_a, applicant=self.sharer, status=GroupApplication.Status.APPROVED)
        self.assertNotContains(self.client.get(self.list_url()), self.game.name)

    # spectra-scenario: group-shared-games / Replay a shared game
    def test_replay_uses_saved_history_and_keeps_original_game_private(self):
        board = chess.Board()
        board.push_uci("e2e4")
        self.game.moves = ["e2e4"]
        self.game.current_fen = board.fen()
        self.game.save(update_fields=["moves", "current_fen"])
        share = self.create_share()
        url = self.replay_url(share)
        self.client.force_login(self.member)
        self.assertContains(self.client.get(self.list_url()), f'href="{url}"')
        response = self.client.get(url)
        self.assertContains(response, self.game.get_result_display())
        data = re.search(r'<script id="replay-data" type="application/json">(.*?)</script>', response.content.decode())
        positions = json.loads(data[1])["positions"]
        self.assertEqual([item["move"] for item in positions], ["", "1. e4"])
        self.assertEqual(positions[0]["fen"], chess.STARTING_FEN)
        self.assertEqual(positions[-1]["fen"], self.game.current_fen)
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertNotContains(response, self.room.name)
        self.assertNotContains(response, 'data-move-url=')
        self.assertEqual(self.client.get(reverse("chess:game-detail", args=[self.game.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("chess:room-detail", args=[self.room.pk])).status_code, 404)
        move_url = reverse("chess:game-move", args=[self.game.pk])
        payload = {"move": "e7e5", "fen": self.game.current_fen}
        self.assertEqual(self.client.post(move_url, payload, content_type="application/json").status_code, 404)

    def test_invalid_history_is_not_served_as_a_replay(self):
        share = self.create_share()
        Game.objects.filter(pk=self.game.pk).update(moves=["a1a9"])
        response = self.client.get(self.replay_url(share))
        self.assertContains(response, 'id="replay-unavailable"')
        self.assertNotContains(response, 'id="replay-data"')
        self.assertNotContains(response, 'id="replay-events"')

    # spectra-scenario: group-shared-games / Jump to a recorded capture while analysis is unavailable
    # spectra-scenario: group-shared-games / Display a valid record without events
    # spectra-scenario: group-shared-games / An invalid record has no event navigation
    def test_shared_replay_supplies_recorded_events_without_review(self):
        share = self.create_share()
        self.client.force_login(self.member)
        response = self.client.get(self.replay_url(share))
        self.assertEqual(response.context["replay_summary"]["events"], [])
        board = chess.Board()
        moves = ["e2e4", "d7d5", "e4d5"]
        for move in moves:
            board.push_uci(move)
        Game.objects.filter(pk=self.game.pk).update(moves=moves, current_fen=board.fen())
        response = self.client.get(self.replay_url(share))
        self.assertContains(response, 'data-replay-ply="3"')
        self.assertContains(response, "2. exd5")
        self.assertContains(response, "吃子")
        self.assertFalse(self.game.reviews.exists())

    # spectra-scenario: group-shared-games / Source-game deletion invalidates multiple shares
    def test_revocation_hides_shares_in_every_group(self):
        from django.utils import timezone

        other = Game.objects.create(room=self.room, name="Other game", status=Game.Status.FINISHED)
        share_a, share_b = self.create_share(), self.create_share(self.group_b)
        other_a = self.create_share(game=other)
        other_b = self.create_share(self.group_b, other)
        Game.objects.filter(pk=self.game.pk).update(access_revoked_at=timezone.now())
        self.assertEqual(self.client.post(self.share_url(), {"group": self.group_a.pk}).status_code, 404)
        for share, visible, viewer in ((share_a, other_a, self.member), (share_b, other_b, self.sharer)):
            self.client.force_login(viewer)
            self.assertEqual(self.client.get(self.replay_url(share)).status_code, 404)
            self.assertEqual(self.client.get(self.review_url(share)).status_code, 404)
            page = self.client.get(reverse("chess:group-shared-games", args=[share.group_id]))
            self.assertNotContains(page, self.replay_url(share))
            self.assertContains(page, self.replay_url(visible))
        self.assertEqual(self.game.group_shares.count(), 2)

    # spectra-scenario: group-shared-games / Reject an unauthorized shared read
    def test_replay_rejects_cross_group_and_withdrawn_links(self):
        share = self.create_share()
        self.assertEqual(self.client.get(self.replay_url(share, self.group_b)).status_code, 404)
        self.client.force_login(self.outside)
        self.assertEqual(self.client.get(self.replay_url(share)).status_code, 404)
        self.client.force_login(self.sharer)
        self.client.post(self.withdraw_url(share))
        self.assertEqual(self.client.get(self.replay_url(share)).status_code, 404)

    # spectra-scenario: post-game-computer-review / Read existing analysis through a valid share
    @override_settings(CHESS_GAME_REVIEW_ENABLED=True)
    def test_group_review_reads_matching_analysis_without_generating_or_updating(self):
        share = self.create_share()
        point = {"kind": "cp", "cp": 20}
        key_moves = [{"index": 0, "kind": "draw"}]
        GameReview.objects.create(game=self.game, fingerprint="older", status=GameReview.Status.RUNNING)
        GameReview.objects.create(
            game=self.game, fingerprint=review_fingerprint(self.game), status=GameReview.Status.COMPLETE,
            points={"0": point}, key_moves=key_moves, key_moves_complete=True,
        )
        saved_reviews = list(GameReview.objects.values())
        self.client.force_login(self.member)
        url = self.review_url(share)
        self.assertContains(self.client.get(self.replay_url(share)), f'data-url="{url}"')
        with patch("apps.chess.review_views.dispatch_review") as dispatch:
            response = self.client.get(url)
            self.assertEqual(response.json(), {
                "state": "complete", "result": self.game.result, "points": [point], "key_moves": key_moves,
            })
            self.assertIn("no-store", response.headers["Cache-Control"])
            self.assertEqual(self.client.post(url).status_code, 405)
            dispatch.assert_not_called()
        self.assertEqual(list(GameReview.objects.values()), saved_reviews)

    # spectra-scenario: post-game-computer-review / Shared analysis is not ready
    @override_settings(CHESS_GAME_REVIEW_ENABLED=True)
    def test_unavailable_shared_analysis_preserves_replay_without_queueing(self):
        share = self.create_share()
        url = self.review_url(share)
        self.client.force_login(self.member)
        with patch("apps.chess.review_views.dispatch_review") as dispatch:
            self.assertEqual(self.client.get(url).json()["state"], "idle")
            self.assertFalse(GameReview.objects.exists())
            self.assertContains(self.client.get(self.replay_url(share)), 'id="replay-data"')
            review = GameReview.objects.create(
                game=self.game, fingerprint=review_fingerprint(self.game), status=GameReview.Status.RUNNING,
                expires_at=now() + timedelta(minutes=1),
            )
            self.assertEqual(self.client.get(url).json()["state"], "running")
            GameReview.objects.filter(pk=review.pk).update(status=GameReview.Status.RETRY)
            self.assertEqual(self.client.get(url).json()["state"], "retry")
            with override_settings(CHESS_GAME_REVIEW_ENABLED=False):
                self.assertEqual(self.client.get(url).json()["state"], "disabled")
                self.assertContains(self.client.get(self.replay_url(share)), 'id="replay-data"')
            dispatch.assert_not_called()

    # spectra-scenario: group-shared-games / Reject an unauthorized shared read
    # spectra-scenario: post-game-computer-review / Review requested outside its scope
    def test_share_does_not_grant_private_review_access(self):
        share = self.create_share()
        self.assertEqual(self.client.get(self.review_url(share, self.group_b)).status_code, 404)
        self.client.force_login(self.outside)
        self.assertEqual(self.client.get(self.review_url(share)).status_code, 404)
        self.client.force_login(self.member)
        private_url = reverse("chess:game-review", args=[self.game.pk])
        self.assertEqual(self.client.get(private_url).status_code, 404)
        self.assertEqual(self.client.post(private_url).status_code, 404)
        self.assertFalse(GameReview.objects.exists())

    # spectra-scenario: group-shared-games / Withdraw and share again
    def test_new_share_opens_for_members_while_withdrawn_replay_and_review_stay_closed(self):
        payload = {"group": self.group_a.pk}
        response = self.client.post(self.share_url(), payload)
        original = GroupGameShare.objects.get(group=self.group_a, game=self.game)
        self.assertRedirects(response, self.replay_url(original))
        self.assertRedirects(self.client.post(self.share_url(), payload), self.replay_url(original))
        self.client.force_login(self.member)
        for url in (self.replay_url(original), self.review_url(original)):
            self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.sharer)
        self.assertEqual(self.client.post(self.withdraw_url(original)).status_code, 302)
        self.assertEqual(self.client.post(self.share_url(), payload).status_code, 302)
        replacement = GroupGameShare.objects.get(group=self.group_a, game=self.game)
        self.client.force_login(self.member)
        for url in (self.replay_url(original), self.review_url(original)):
            self.assertEqual(self.client.get(url).status_code, 404)
        for url in (self.replay_url(replacement), self.review_url(replacement)):
            self.assertEqual(self.client.get(url).status_code, 200)

    # spectra-scenario: group-shared-games / Reject an unauthorized shared read
    # spectra-scenario: group-shared-games / Membership or source ceases to exist
    def test_removing_a_viewer_then_deleting_the_source_blocks_all_shared_reads(self):
        share = self.create_share()
        urls = (self.list_url(), self.replay_url(share), self.review_url(share))
        viewer = Client()
        viewer.force_login(self.member)
        for url in urls:
            self.assertEqual(viewer.get(url).status_code, 200)

        membership = GroupApplication.objects.get(group=self.group_a, applicant=self.member)
        self.client.force_login(self.admin)
        remove = reverse("chess:group-member-remove", args=[self.group_a.pk, membership.pk])
        self.assertEqual(self.client.post(remove).status_code, 302)
        for url in urls:
            self.assertEqual(viewer.get(url).status_code, 404)
        self.assertTrue(GroupGameShare.objects.filter(pk=share.pk).exists())

        self.game.delete()
        self.assertNotContains(self.client.get(self.list_url()), "Shared game")
        for url in urls[1:]:
            self.assertEqual(self.client.get(url).status_code, 404)
