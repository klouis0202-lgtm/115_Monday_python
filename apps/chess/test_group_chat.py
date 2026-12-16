from io import BytesIO
from uuid import uuid4
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from apps.accounts.models import UserProfile

from .group_chat import clean_group_chat_images
from .models import GroupApplication, GroupChatImageDeletion, RoomGroup


class GroupChatTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.owner = users.create_user(username="chat-owner")
        cls.member = users.create_user(username="chat-member")
        cls.other = users.create_user(username="chat-outsider")
        cls.group = RoomGroup.objects.create(owner=cls.owner, name="Chat")
        cls.membership = GroupApplication.objects.create(
            group=cls.group, applicant=cls.member, status=GroupApplication.Status.APPROVED,
        )
        cls.url = f"/chess/group/{cls.group.pk}/chat/"

    def message(self, text, key=None):
        return self.client.post(self.url, {"text": text, "request_id": key or uuid4()})

    # spectra-scenario: group-chat / A failed or retried submission preserves history
    def test_retries_and_cursor(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.message(" ").status_code, 400)
        key = uuid4()
        first = self.message("First", key)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(self.message("First", key).json(), first.json())
        second = self.message("Second").json()
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(self.url).json()["items"], [first.json(), second])
        self.assertEqual(self.client.get(self.url, {"after": first.json()["id"]}).json()["items"], [second])

    # spectra-scenario: group-chat / Outsiders and removed members cannot open old chat links
    def test_requires_current_membership(self):
        for player in (self.other, self.member):
            if player == self.member:
                GroupApplication.objects.filter(pk=self.membership.pk).update(status=GroupApplication.Status.REMOVED)
            self.client.force_login(player)
            self.assertEqual(self.client.get(self.url).status_code, 404)
            self.assertEqual(self.message("Hidden").status_code, 404)

    # spectra-scenario: group-chat / An eligible author sends a message with a profile avatar
    # spectra-scenario: group-chat / An avatar is unavailable or access has ended
    @override_settings(STORAGES={
        **settings.STORAGES,
        "user_uploads": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    })
    def test_avatar_access_follows_group_and_current_memberships(self):
        self.client.force_login(self.member)
        self.assertIsNone(self.message("No avatar").json()["avatar_url"])
        image = BytesIO()
        Image.new("RGB", (3, 3), color="red").save(image, format="WEBP")
        storage = storages["user_uploads"]
        key = storage.save("avatars/chat-avatar.webp", ContentFile(image.getvalue()))
        UserProfile.objects.update_or_create(user=self.member, defaults={"avatar_key": key})

        message = self.message("Avatar").json()
        url = f"{self.url}{message['id']}/avatar/"
        self.assertEqual(message["avatar_url"], url)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.url).json()["items"][-1]["avatar_url"], url)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/webp")
        self.assertEqual(response.content, image.getvalue())
        self.assertIn("private", response["Cache-Control"])
        self.assertIn("no-store", response["Cache-Control"])

        other_group = RoomGroup.objects.create(owner=self.owner, name="Other chat")
        self.assertEqual(
            self.client.get(f"/chess/group/{other_group.pk}/chat/{message['id']}/avatar/").status_code, 404,
        )
        storage.delete(key)
        self.assertEqual(self.client.get(url).status_code, 404)
        storage.save(key, ContentFile(image.getvalue()))

        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)
        GroupApplication.objects.filter(pk=self.membership.pk).update(status=GroupApplication.Status.REMOVED)
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertIsNone(self.client.get(self.url).json()["items"][-1]["avatar_url"])

    # spectra-scenario: group-chat / A second member sees a new message and its image
    # spectra-scenario: group-chat / Outsiders and removed members cannot open old chat links
    @override_settings(STORAGES={
        **settings.STORAGES,
        "user_uploads": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    })
    def test_image_access_follows_membership(self):
        self.client.force_login(self.owner)
        image = BytesIO()
        Image.new("RGB", (3, 3), color="red").save(image, format="PNG")
        response = self.client.post(self.url, {
            "request_id": uuid4(),
            "image": SimpleUploadedFile("test.png", image.getvalue()),
        })
        self.assertEqual(response.status_code, 201)
        url = response.json()["image_url"]
        self.client.force_login(self.member)
        file_response = self.client.get(url)
        self.assertEqual(file_response["Content-Type"], "image/webp")
        self.assertTrue(b"".join(file_response.streaming_content))
        GroupApplication.objects.filter(pk=self.membership.pk).update(status=GroupApplication.Status.REMOVED)
        self.assertEqual(self.client.get(url).status_code, 404)

    # spectra-scenario: group-chat / A failed or retried submission preserves history
    def test_bad_and_large_images_are_rejected(self):
        self.client.force_login(self.owner)
        for contents in (b"invalid", b"x" * (5 * 1024 * 1024 + 1)):
            response = self.client.post(self.url, {
                "request_id": uuid4(), "text": "valid text",
                "image": SimpleUploadedFile("test.png", contents),
            })
            self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get(self.url).json()["items"], [])

    @override_settings(STORAGES={
        **settings.STORAGES,
        "user_uploads": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    })
    def test_uncertain_upload_is_queued_for_cleanup(self):
        self.client.force_login(self.owner)
        upload = BytesIO()
        Image.new("RGB", (3, 3)).save(upload, format="PNG")
        storage = storages["user_uploads"]
        save = storage.save

        def save_then_disconnect(key, content):
            save(key, content)
            raise OSError("simulated disconnect after upload")

        with patch.object(storage, "save", side_effect=save_then_disconnect), self.assertLogs(
            "apps.chess.group_chat", level="ERROR",
        ):
            result = self.client.post(self.url, {
                "request_id": uuid4(), "image": SimpleUploadedFile("test.png", upload.getvalue()),
            })
        self.assertEqual(result.status_code, 503)
        self.assertEqual(self.client.get(self.url).json()["items"], [])
        key = GroupChatImageDeletion.objects.get().image_key
        self.assertTrue(storage.exists(key))
        clean_group_chat_images.run()
        self.assertFalse(storage.exists(key))
        self.assertFalse(GroupChatImageDeletion.objects.exists())
