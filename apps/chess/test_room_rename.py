from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Challenge, Game, GroupApplication, Room, RoomGroup


@override_settings(CACHES={
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "room-rename-tests"},
})
class RoomRenameTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.owner = users.create_user(username="room-rename-owner")
        cls.admin = users.create_user(username="room-rename-group-admin")
        cls.group = RoomGroup.objects.create(owner=cls.admin, name="Chess Club")
        cls.membership = GroupApplication.objects.create(
            group=cls.group, applicant=cls.owner, status=GroupApplication.Status.APPROVED,
        )
        cls.room = Room.objects.create(owner=cls.owner, group=cls.group, name="Opening")
        cls.game = Game.objects.create(room=cls.room, name="Recorded game")
        cls.trial = Challenge.objects.create(room=cls.room, host=cls.owner, scoring_version="1")
        cls.detail = reverse("chess:room-detail", args=[cls.room.pk])
        cls.url = f"{cls.detail}rename/"

    # spectra-scenario: analysis-room-creation / A player renames a room in a group
    def test_rename_refreshes_room_lists_and_search_and_preserves_records(self):
        self.client.force_login(self.owner)
        personal = reverse("chess:room-list-data")
        grouped = reverse("chess:group-room-list-data", args=[self.group.pk])
        old_code = self.room.code
        self.assertEqual(self.client.get(personal).json()["items"][0]["name"], "Opening")
        self.assertEqual(self.client.get(grouped).json()["items"][0]["name"], "Opening")
        self.assertEqual(self.client.get(personal, {"q": "Opening"}).json()["total"], 1)
        self.assertEqual(self.client.get(personal, {"q": "Endgame"}).json()["total"], 0)
        self.assertContains(self.client.get(self.detail), f'href="{self.url}"')
        self.assertEqual(self.client.get(self.url).context["form"]["name"].value(), "Opening")

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(self.url, {"name": "  Endgame  ", "code": "FORGED", "group": ""})
        self.assertRedirects(response, self.detail)
        self.assertContains(self.client.get(self.detail), "Endgame")
        self.assertEqual(self.client.get(personal).json()["items"][0]["name"], "Endgame")
        self.assertEqual(self.client.get(grouped).json()["items"][0]["name"], "Endgame")
        self.assertEqual(self.client.get(personal, {"q": "Opening"}).json()["total"], 0)
        self.assertEqual(self.client.get(personal, {"q": "Endgame"}).json()["items"][0]["detail_url"], self.detail)
        self.room.refresh_from_db()
        self.assertEqual(self.room.code, old_code)
        self.assertEqual(self.room.group_id, self.group.pk)
        self.assertTrue(self.room.games.filter(pk=self.game.pk).exists())
        self.assertTrue(self.room.trials.filter(pk=self.trial.pk).exists())

    # spectra-scenario: analysis-room-creation / A player renames a room in a group
    def test_owner_can_rename_personal_and_former_group_rooms(self):
        GroupApplication.objects.filter(pk=self.membership.pk).update(status=GroupApplication.Status.REMOVED)
        personal_room = Room.objects.create(owner=self.owner, name="Personal")
        self.client.force_login(self.owner)
        for room in (self.room, personal_room):
            detail = reverse("chess:room-detail", args=[room.pk])
            self.assertRedirects(self.client.post(f"{detail}rename/", {"name": "Renamed"}), detail)
            room.refresh_from_db()
            self.assertEqual(room.name, "Renamed")

    # spectra-scenario: analysis-room-creation / A room rename fails validation or authorization
    def test_invalid_unauthorized_or_revoked_rename_preserves_name(self):
        self.client.force_login(self.owner)
        for name in (" ", "x" * 101):
            with self.subTest(name=name), self.captureOnCommitCallbacks() as callbacks:
                response = self.client.post(self.url, {"name": name})
                self.assertEqual(response.status_code, 400)
                self.assertIn("name", response.context["form"].errors)
                self.assertEqual(callbacks, [])
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url, {"name": "Forbidden"}).status_code, 404)
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.owner)
        self.assertEqual(csrf_client.post(self.url, {"name": "Forbidden"}).status_code, 403)

        Room.objects.filter(pk=self.room.pk).update(access_revoked_at=timezone.now())
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url, {"name": "Revoked"}).status_code, 404)
        self.room.refresh_from_db()
        self.assertEqual(self.room.name, "Opening")
