import hashlib
import json

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import UserProfile

from .models import Room


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class PlayerNamePrivacyTests(TestCase):
    display_name_url = "/accounts/display-name/"

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def make_room(self, username, **profile_fields):
        owner = get_user_model().objects.create_user(username=username, email="rook@example.com")
        UserProfile.objects.create(user=owner, **profile_fields)
        room = Room.objects.create(owner=owner, name="Study", code="study")
        self.client.force_login(owner)
        return room

    def assert_public_name(self, room, display_name, *private_names):
        room_page = self.client.get(reverse("chess:room-detail", args=[room.pk]))
        list_page = self.client.get(reverse("chess:room-list"))
        listing = self.client.get(reverse("chess:room-list-data"))
        self.assertContains(room_page, f"建立者：{display_name}")
        self.assertContains(list_page, f"您好，{display_name}")
        self.assertEqual(listing.json()["items"][0]["owner_name"], display_name)
        for private_name in private_names:
            self.assertNotContains(room_page, private_name)
            self.assertNotContains(list_page, private_name)
            self.assertNotContains(listing, private_name)

    def test_generated_display_name_appears_without_private_signup_name(self):
        room = self.make_room("internal-rook", private_username="rook@example.com", display_name="Player 217")
        self.assert_public_name(room, "Player 217", "rook@example.com", "internal-rook")

    def test_legacy_email_fallback_uses_neutral_name_instead_of_old_cached_value(self):
        room = self.make_room("rook@example.com", legacy_username_login=True)
        user_id = room.owner_id
        cache.set(f"room-list:version:{user_id}", "before-cutover", timeout=None)
        parts = json.dumps([user_id, "before-cutover", None, "", 1], ensure_ascii=True)
        old_key = "room-list:data:" + hashlib.sha256(parts.encode()).hexdigest()
        cache.set(old_key, {"items": [{"owner_name": "rook@example.com"}]})

        self.assert_public_name(room, f"玩家 {user_id}", "rook@example.com")

    def test_existing_safe_legacy_username_remains_visible(self):
        room = self.make_room("legacy-rook", legacy_username_login=True)
        self.assert_public_name(room, "legacy-rook", "rook@example.com")

    def test_display_name_containing_email_uses_neutral_name(self):
        room = self.make_room("legacy-rook", legacy_username_login=True, display_name="Rook <rook@example.com>")
        self.assert_public_name(room, f"玩家 {room.owner_id}", "rook@example.com")
        response = self.client.post(reverse("chess:game-create", args=[room.pk]), {"name": ""})
        self.assertContains(response, f"建立者：玩家 {room.owner_id}", status_code=400)
        self.assertNotContains(response, "rook@example.com", status_code=400)

    def test_new_account_without_display_name_never_uses_internal_username(self):
        room = self.make_room("quietrook", private_username="quietrook")
        self.assert_public_name(room, f"玩家 {room.owner_id}", "quietrook")

    def test_rename_updates_warmed_room_list_after_commit(self):
        room = self.make_room("internal-rook", private_username="quietrook", display_name="Player 217")
        other = get_user_model().objects.create_user(username="other")
        UserProfile.objects.create(user=other, display_name="其他玩家")
        listing_url = reverse("chess:room-list-data")
        self.assertEqual(self.client.get(listing_url).json()["items"][0]["owner_name"], "Player 217")
        self.assertContains(self.client.get(reverse("chess:room-list")), f'href="{self.display_name_url}"')
        self.assertContains(self.client.get(self.display_name_url), "Player 217")

        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            response = self.client.post(self.display_name_url, {"display_name": " 小棋 ", "user_id": other.pk})
            self.assertRedirects(response, reverse("chess:room-list"), fetch_redirect_response=False)
            self.assertEqual(self.client.get(listing_url).json()["items"][0]["owner_name"], "Player 217")

        self.assertEqual(len(callbacks), 1)
        self.assert_public_name(room, "小棋", "quietrook", "rook@example.com")
        self.assertEqual(UserProfile.objects.get(user=room.owner).private_username, "quietrook")
        self.assertEqual(UserProfile.objects.get(user=other).display_name, "其他玩家")

    def test_rename_rejects_private_identifiers_without_changing_the_profile(self):
        room = self.make_room("internal-rook", private_username="quietrook", display_name="Player 217")
        for display_name in ("QuietRook", "Rook <rook@example.com>", "棋" * 51):
            with self.subTest(display_name=display_name):
                with self.captureOnCommitCallbacks() as callbacks:
                    response = self.client.post(self.display_name_url, {"display_name": display_name})
                self.assertEqual(response.status_code, 200)
                self.assertIn("display_name", response.context["form"].errors)
                self.assertFalse(callbacks)
        self.assert_public_name(room, "Player 217", "quietrook", "rook@example.com")

    def test_blank_name_restores_neutral_label_even_for_legacy_account(self):
        room = self.make_room("legacy-rook", legacy_username_login=True, display_name="原本的名稱")
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(self.display_name_url, {"display_name": "  "})
        self.assertRedirects(response, reverse("chess:room-list"))
        self.assert_public_name(room, f"玩家 {room.owner_id}", "legacy-rook", "rook@example.com")

    def test_name_update_requires_authentication_and_csrf_token(self):
        room = self.make_room("internal-rook", display_name="Player 217")
        self.client.logout()
        response = self.client.post(self.display_name_url, {"display_name": "小棋"})
        self.assertRedirects(response, f"{reverse('account_login')}?next={self.display_name_url}", fetch_redirect_response=False)

        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(room.owner)
        self.assertEqual(csrf_client.post(self.display_name_url, {"display_name": "小棋"}).status_code, 403)
        self.assertEqual(UserProfile.objects.get(user=room.owner).display_name, "Player 217")
