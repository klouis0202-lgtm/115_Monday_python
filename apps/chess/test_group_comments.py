from uuid import uuid4

from django.contrib.auth import get_user_model
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.timezone import now

from apps.accounts.models import UserProfile

from .models import Game, GroupApplication, GroupGameComment, GroupGameShare, Room, RoomGroup


class GroupCommentsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.owner = users.create_user(username="comment-owner")
        cls.member = users.create_user(username="comment-member")
        UserProfile.objects.create(user=cls.member, display_name="Public commenter")
        cls.group_a = RoomGroup.objects.create(owner=cls.owner, name="Comment group A")
        cls.group_b = RoomGroup.objects.create(owner=cls.owner, name="Comment group B")
        cls.membership = GroupApplication.objects.create(
            group=cls.group_a, applicant=cls.member, status=GroupApplication.Status.APPROVED,
        )
        cls.room = Room.objects.create(owner=cls.owner, name="Comment room")
        cls.game = Game.objects.create(room=cls.room, status=Game.Status.FINISHED, result=Game.Result.DRAW)
        cls.share_a = GroupGameShare.objects.create(group=cls.group_a, game=cls.game, sharer=cls.owner)
        cls.share_b = GroupGameShare.objects.create(group=cls.group_b, game=cls.game, sharer=cls.owner)

    def url(self, share, group=None):
        return f"/chess/group/{group.pk if group else share.group_id}/shared-games/{share.pk}/comments/"

    def post(self, share, text="Discuss this move", request_id=None):
        return self.client.post(self.url(share), {"text": text, "request_id": request_id or uuid4()})

    @override_settings(CHESS_GAME_REVIEW_ENABLED=False)
    def test_replay_exposes_comment_form_without_engine_review(self):
        self.client.force_login(self.member)
        args = [self.group_a.pk, self.share_a.pk]
        replay = self.client.get(reverse("chess:group-game-replay", args=args))
        self.assertContains(replay, 'data-replay-step="next"')
        self.assertContains(replay, f'action="{self.url(self.share_a)}"')
        self.assertEqual(self.client.get(reverse("chess:group-game-review", args=args)).json()["state"], "disabled")

    # spectra-scenario: group-shared-games / One game is shared to two groups
    def test_only_members_see_comments_on_their_own_share(self):
        self.client.force_login(self.member)
        posted = self.post(self.share_a, "Discuss <this> move")
        self.assertEqual(posted.status_code, 201)
        self.assertEqual(posted.json()["author"], "Public commenter")
        self.assertEqual(posted.json()["text"], "Discuss <this> move")
        self.assertTrue(posted.json()["created_at"])
        self.assertEqual(self.client.get(self.url(self.share_b)).status_code, 404)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.url(self.share_a)).json()["items"], [posted.json()])
        self.assertEqual(self.client.get(self.url(self.share_b)).json()["items"], [])
        self.assertEqual(self.client.get(self.url(self.share_a, self.group_b)).status_code, 404)

    # spectra-scenario: group-shared-games / An old share link loses access
    def test_withdrawal_and_reshare_start_a_new_conversation(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.post(self.share_a).status_code, 201)
        self.client.post(f"/chess/group/{self.group_a.pk}/shared-games/{self.share_a.pk}/withdraw/")
        self.assertEqual(self.client.get(self.url(self.share_a)).status_code, 404)
        self.assertEqual(self.post(self.share_a).status_code, 404)
        replacement = GroupGameShare.objects.create(group=self.group_a, game=self.game, sharer=self.owner)
        self.assertEqual(self.client.get(self.url(replacement)).json()["items"], [])

    # spectra-scenario: group-shared-games / An old share link loses access
    def test_source_game_and_room_revocation_deny_both_methods(self):
        self.client.force_login(self.owner)
        for record in (self.game, self.room):
            with self.subTest(record=record):
                record.access_revoked_at = now()
                record.save(update_fields=["access_revoked_at"])
                self.assertEqual(self.client.get(self.url(self.share_a)).status_code, 404)
                self.assertEqual(self.post(self.share_a).status_code, 404)
                record.access_revoked_at = None
                record.save(update_fields=["access_revoked_at"])

    def test_removed_member_loses_both_methods(self):
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(self.url(self.share_a)).status_code, 200)
        GroupApplication.objects.filter(pk=self.membership.pk).update(status=GroupApplication.Status.REMOVED)
        self.assertEqual(self.client.get(self.url(self.share_a)).status_code, 404)
        self.assertEqual(self.post(self.share_a).status_code, 404)

    def set_commenter_avatar(self, key, contents):
        storages["user_uploads"].save(key, ContentFile(contents))
        UserProfile.objects.filter(user=self.member).update(avatar_key=key)

    # spectra-scenario: group-shared-games / A member sees an updated avatar beside a comment
    @override_settings(STORAGES={
        **settings.STORAGES,
        "user_uploads": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    })
    def test_comment_uses_current_avatar_from_private_share_route(self):
        self.client.force_login(self.member)
        self.assertIsNone(self.post(self.share_a).json()["avatar_url"])
        self.set_commenter_avatar("avatars/original.webp", b"first")
        self.client.force_login(self.owner)
        item = self.client.get(self.url(self.share_a)).json()["items"][0]
        avatar_url = item["avatar_url"]
        self.assertTrue(avatar_url.startswith(self.url(self.share_a)))
        self.assertNotIn("avatars/original.webp", str(item))
        self.assertEqual(self.client.get(avatar_url).content, b"first")
        self.set_commenter_avatar("avatars/replacement.webp", b"new")
        response = self.client.get(avatar_url)
        self.assertEqual(response.content, b"new")
        self.assertEqual(response["Content-Type"], "image/webp")
        self.assertIn("private", response["Cache-Control"])
        self.assertIn("no-store", response["Cache-Control"])
        storages["user_uploads"].delete("avatars/replacement.webp")
        self.assertEqual(self.client.get(avatar_url).status_code, 404)

    # spectra-scenario: group-shared-games / An old avatar link cannot outlive its share or access
    @override_settings(STORAGES={
        **settings.STORAGES,
        "user_uploads": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    })
    def test_comment_avatar_rechecks_current_viewer_author_and_share(self):
        self.set_commenter_avatar("avatars/private.webp", b"avatar")
        self.client.force_login(self.member)
        avatar_url = self.post(self.share_a).json()["avatar_url"]
        self.assertEqual(self.client.get(avatar_url).status_code, 200)
        outsider = get_user_model().objects.create_user(username="comment-avatar-outsider")
        self.client.force_login(outsider)
        self.assertEqual(self.client.get(avatar_url).status_code, 404)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(avatar_url.replace(self.url(self.share_a), self.url(self.share_b))).status_code, 404)
        for source in (self.game, self.room):
            source.access_revoked_at = now()
            source.save(update_fields=["access_revoked_at"])
            self.assertEqual(self.client.get(avatar_url).status_code, 404)
            source.access_revoked_at = None
            source.save(update_fields=["access_revoked_at"])
        GroupApplication.objects.filter(pk=self.membership.pk).update(status=GroupApplication.Status.REMOVED)
        self.assertIsNone(self.client.get(self.url(self.share_a)).json()["items"][0]["avatar_url"])
        self.assertEqual(self.client.get(avatar_url).status_code, 404)
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(avatar_url).status_code, 404)
        self.client.force_login(self.owner)
        GroupApplication.objects.filter(pk=self.membership.pk).update(status=GroupApplication.Status.APPROVED)
        self.share_a.delete()
        self.assertEqual(self.client.get(avatar_url).status_code, 404)

    def test_bounded_pagination_validation_and_idempotent_submission(self):
        self.client.force_login(self.owner)
        key = uuid4()
        self.assertEqual(self.post(self.share_a, " ").status_code, 400)
        first = self.post(self.share_a, request_id=key)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(self.post(self.share_a, request_id=key).json(), first.json())
        second = self.post(self.share_a, "New comment").json()
        self.assertEqual(self.client.get(self.url(self.share_a), {"before": second["id"]}).json()["items"], [first.json()])
        self.assertEqual(self.client.get(self.url(self.share_a), {"after": first.json()["id"]}).json()["items"], [second])
        GroupGameComment.objects.bulk_create([
            GroupGameComment(share=self.share_a, author=self.owner, request_id=uuid4(), text=str(index))
            for index in range(31)
        ])
        newest = self.client.get(self.url(self.share_a)).json()
        self.assertEqual(len(newest["items"]), 30)
        self.assertTrue(newest["more"])
        earliest = self.client.get(self.url(self.share_a), {"before": newest["items"][0]["id"]}).json()
        self.assertEqual(earliest["items"], [first.json(), second, {**earliest["items"][-1], "text": "0"}])
        self.assertFalse(earliest["more"])
