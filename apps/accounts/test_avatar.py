from io import BytesIO
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .forms import AvatarUploadForm
from .models import UserProfile


def upload_image(image_format="PNG", size=(400, 350)):
    output = BytesIO()
    Image.new("RGB", size, "navy").save(output, format=image_format)
    return SimpleUploadedFile("original.png", output.getvalue())


class AvatarProfileTests(TestCase):
    def test_existing_profile_has_no_avatar_by_default(self):
        user = get_user_model().objects.create_user(username="player")
        profile = UserProfile.objects.create(user=user, display_name="Player")
        profile.refresh_from_db()
        self.assertEqual(profile.display_name, "Player")
        self.assertEqual(profile.avatar_key, "")


class AvatarImageTests(SimpleTestCase):
    # spectra-scenario: profile-avatars / Valid upload is converted
    def test_supported_images_are_converted_to_webp(self):
        for image_format in ("JPEG", "PNG", "WEBP"):
            with self.subTest(image_format=image_format):
                form = AvatarUploadForm({}, {"avatar": upload_image(image_format)})
                self.assertTrue(form.is_valid(), form.errors)
                with Image.open(form.cleaned_data["avatar"]) as avatar:
                    self.assertEqual(avatar.format, "WEBP")
                    self.assertEqual(avatar.size, (256, 256))
                    self.assertNotIn("exif", avatar.info)

    # spectra-scenario: profile-avatars / Invalid image is rejected
    def test_invalid_images_are_rejected(self):
        animation = BytesIO()
        Image.new("RGB", (8, 8), "red").save(
            animation, format="PNG", save_all=True, append_images=[Image.new("RGB", (8, 8), "blue")]
        )
        for uploaded in (
            SimpleUploadedFile("empty.png", b""),
            SimpleUploadedFile("fake.png", b"invalid", content_type="image/png"),
            SimpleUploadedFile("large.png", b"x" * (5 * 1024 * 1024 + 1)),
            SimpleUploadedFile("animated.png", animation.getvalue()),
            upload_image("GIF"),
            upload_image(size=(4001, 4000)),
        ):
            with self.subTest(name=uploaded.name, size=uploaded.size):
                self.assertFalse(AvatarUploadForm({}, {"avatar": uploaded}).is_valid())

    # spectra-scenario: profile-avatars / Valid upload is converted
    def test_exif_orientation_is_applied_and_stripped(self):
        output = BytesIO()
        image = Image.new("RGB", (80, 40), "blue")
        image.paste("red", (0, 0, 40, 40))
        exif = image.getexif()
        exif[274] = 6
        image.save(output, format="JPEG", exif=exif)
        form = AvatarUploadForm({}, {"avatar": SimpleUploadedFile("rotated.jpg", output.getvalue())})
        self.assertTrue(form.is_valid(), form.errors)
        with Image.open(form.cleaned_data["avatar"]) as avatar:
            self.assertEqual(avatar.size, (40, 40))
            self.assertGreater(avatar.getpixel((20, 5))[0], 200)
            self.assertGreater(avatar.getpixel((20, 35))[2], 200)
            self.assertNotIn("exif", avatar.info)


class AvatarStorageTestCase(TestCase):
    def setUp(self):
        storage_settings = override_settings(STORAGES={
            **settings.STORAGES,
            "user_uploads": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        })
        storage_settings.enable()
        self.addCleanup(storage_settings.disable)
        self.storage = storages["user_uploads"]
        self.user = get_user_model().objects.create_user(username="owner")
        self.other = get_user_model().objects.create_user(username="other")


class AvatarReadTests(AvatarStorageTestCase):
    # spectra-scenario: profile-avatars / Avatar read is scoped to the current account
    def test_reads_own_current_image_only(self):
        key = self.storage.save("avatars/current.webp", ContentFile(b"webp bytes"))
        UserProfile.objects.create(user=self.user, avatar_key=key)
        url = "/accounts/avatar/"
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url, {"key": key}).status_code, 404)
        self.client.force_login(self.user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/webp")
        self.assertIn("private", response["Cache-Control"])
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(response.content, b"webp bytes")
        self.storage.delete(key)
        self.assertEqual(self.client.get(url).status_code, 404)


class AvatarUpdateTests(AvatarStorageTestCase):
    def setUp(self):
        super().setUp()
        self.old_key = self.storage.save("avatars/old.webp", ContentFile(b"old"))
        self.profile = UserProfile.objects.create(user=self.user, avatar_key=self.old_key)

    def current_key(self):
        self.profile.refresh_from_db()
        return self.profile.avatar_key

    def test_each_update_only_cleans_up_the_previous_image_after_commit(self):
        from .avatars import update_avatar

        with self.captureOnCommitCallbacks(execute=True):
            update_avatar(self.user.pk, ContentFile(b"first"))
            first = self.current_key()
            update_avatar(self.user.pk, ContentFile(b"second"))
            second = self.current_key()
            self.assertEqual(len({self.old_key, first, second}), 3)
            for key in (self.old_key, first, second):
                self.assertTrue(self.storage.exists(key))
        self.assertFalse(self.storage.exists(self.old_key))
        self.assertFalse(self.storage.exists(first))
        self.assertTrue(self.storage.exists(second))
        with self.captureOnCommitCallbacks(execute=True):
            update_avatar(self.user.pk)
            self.assertEqual(self.current_key(), "")
            self.assertTrue(self.storage.exists(second))
        self.assertFalse(self.storage.exists(second))

    # spectra-scenario: profile-avatars / Avatar storage fails during replacement
    def test_failed_upload_preserves_the_previous_image(self):
        from .avatars import AvatarUpdateError, update_avatar

        with patch.object(self.storage, "save", side_effect=OSError), self.assertLogs("apps.accounts.avatars"):
            with self.assertRaises(AvatarUpdateError):
                update_avatar(self.user.pk, ContentFile(b"replacement"))
        self.assertEqual(self.current_key(), self.old_key)
        self.assertTrue(self.storage.exists(self.old_key))

    # spectra-scenario: profile-avatars / Profile update fails after storage succeeds
    def test_rollback_cleans_up_the_unreferenced_upload(self):
        from .avatars import AvatarUpdateError, update_avatar

        with patch.object(UserProfile, "save", side_effect=DatabaseError), self.assertLogs("apps.accounts.avatars"):
            with self.assertRaises(AvatarUpdateError):
                update_avatar(self.user.pk, ContentFile(b"replacement"))
        self.assertEqual(self.current_key(), self.old_key)
        self.assertEqual(self.storage.listdir("avatars")[1], ["old.webp"])

    # spectra-scenario: profile-avatars / Previous image cannot be deleted
    def test_cleanup_failure_preserves_the_committed_replacement(self):
        from .avatars import update_avatar

        with patch.object(self.storage, "delete", side_effect=OSError):
            with self.assertLogs("apps.accounts.avatars"), self.captureOnCommitCallbacks(execute=True):
                update_avatar(self.user.pk, ContentFile(b"replacement"))
        self.assertNotEqual(self.current_key(), self.old_key)
        self.assertTrue(self.storage.exists(self.current_key()))


class AvatarPageTests(AvatarStorageTestCase):
    # spectra-scenario: profile-avatars / Existing account has no avatar
    # spectra-scenario: profile-avatars / First upload or replacement succeeds
    # spectra-scenario: profile-avatars / Player removes their avatar
    def test_manage_avatar_from_the_profile_page(self):
        self.client.force_login(self.user)
        profile_url = reverse("accounts:display_name")
        room_url = reverse("chess:room-list")
        read_url = reverse("accounts:avatar")

        self.assertContains(self.client.get(room_url), f'href="{profile_url}"')
        for url in (profile_url, room_url):
            self.assertNotContains(self.client.get(url), f'src="{read_url}"')

        keys = []
        for _ in range(2):
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(profile_url, {"action": "avatar_upload", "avatar": upload_image()})
            self.assertRedirects(response, profile_url)
            keys.append(UserProfile.objects.get(user=self.user).avatar_key)
            for url in (profile_url, room_url):
                self.assertContains(self.client.get(url), f'src="{read_url}"')
        self.assertNotEqual(keys[0], keys[1])
        self.assertFalse(self.storage.exists(keys[0]))
        with self.captureOnCommitCallbacks(execute=True):
            self.assertRedirects(self.client.post(profile_url, {"action": "avatar_remove"}), profile_url)
        self.assertFalse(self.storage.exists(keys[1]))
        self.assertEqual(self.client.get(read_url).status_code, 404)
        for url in (profile_url, room_url):
            self.assertNotContains(self.client.get(url), f'src="{read_url}"')

    # spectra-scenario: profile-avatars / Unauthorized change
    def test_anonymous_and_csrf_invalid_requests_cannot_upload(self):
        url = reverse("accounts:display_name")
        data = {"action": "avatar_upload", "avatar": upload_image()}
        self.assertEqual(self.client.post(url, data).status_code, 302)
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.user)
        self.assertEqual(protected.post(url, {**data, "avatar": upload_image()}).status_code, 403)
        self.assertFalse(UserProfile.objects.filter(user=self.user).exists())

    # spectra-scenario: profile-avatars / Invalid image is rejected
    # spectra-scenario: profile-avatars / Avatar storage fails during replacement
    def test_invalid_images_and_storage_errors_are_reported_without_replacing_avatar(self):
        self.client.force_login(self.user)
        key = self.storage.save("avatars/old.webp", ContentFile(b"old"))
        UserProfile.objects.create(user=self.user, avatar_key=key)
        url = reverse("accounts:display_name")
        response = self.client.post(
            url, {"action": "avatar_upload", "avatar": SimpleUploadedFile("broken.png", b"broken")}
        )
        self.assertTrue(response.context["avatar_form"].errors["avatar"])
        with patch.object(self.storage, "save", side_effect=OSError), self.assertLogs("apps.accounts.avatars"):
            response = self.client.post(url, {"action": "avatar_upload", "avatar": upload_image()})
        self.assertTrue(response.context["avatar_form"].non_field_errors())
        self.assertEqual(UserProfile.objects.get(user=self.user).avatar_key, key)
        self.assertEqual(self.client.get(reverse("accounts:avatar")).content, b"old")
