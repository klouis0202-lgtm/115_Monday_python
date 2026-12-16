from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import GroupApplication, Room, RoomGroup


@override_settings(CACHES={
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "group-rename-tests"},
})
class GroupRenameTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.owner = users.create_user(username="rename-admin")
        cls.member = users.create_user(username="rename-member")
        cls.former = users.create_user(username="rename-former")
        cls.group = RoomGroup.objects.create(owner=cls.owner, name="Opening Club")
        GroupApplication.objects.create(
            group=cls.group, applicant=cls.member, status=GroupApplication.Status.APPROVED,
        )
        GroupApplication.objects.create(
            group=cls.group, applicant=cls.former, status=GroupApplication.Status.REMOVED,
        )
        for player in (cls.member, cls.former):
            Room.objects.create(owner=player, group=cls.group, name="Practice")
        cls.url = f"/chess/group/{cls.group.pk}/rename/"
        cls.detail = reverse("chess:group-detail", args=[cls.group.pk])

    # spectra-scenario: group-membership / An administrator renames a group with member-owned rooms
    def test_rename_preserves_identity_and_refreshes_room_lists(self):
        clients = {player: Client() for player in (self.member, self.former)}
        personal = reverse("chess:room-list-data")
        grouped = reverse("chess:group-room-list-data", args=[self.group.pk])
        for player, client in clients.items():
            client.force_login(player)
            self.assertEqual(client.get(personal).json()["items"][0]["group_name"], "Opening Club")
        self.assertEqual(clients[self.member].get(grouped).json()["items"][0]["group_name"], "Opening Club")

        self.client.force_login(self.owner)
        self.assertContains(self.client.get(self.detail), f'href="{self.url}"')
        original_code = self.group.join_code
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(self.url, {"name": "  Endgame Club  ", "join_code": "FORGED"})
        self.assertRedirects(response, self.detail)
        self.group.refresh_from_db()
        self.assertEqual(self.group.name, "Endgame Club")
        self.assertEqual(self.group.join_code, original_code)
        self.assertContains(self.client.get(self.detail), "Endgame Club")
        self.assertContains(self.client.get(reverse("chess:group-list")), "Endgame Club")
        for client in clients.values():
            self.assertEqual(client.get(personal).json()["items"][0]["group_name"], "Endgame Club")
        self.assertEqual(clients[self.member].get(grouped).json()["items"][0]["group_name"], "Endgame Club")

    # spectra-scenario: group-membership / A group rename fails validation or authorization
    def test_invalid_or_unauthorized_rename_preserves_name(self):
        RoomGroup.objects.create(owner=self.owner, name="Taken")
        self.client.force_login(self.owner)
        for name in (" ", "x" * 101, " Taken "):
            with self.subTest(name=name), self.captureOnCommitCallbacks() as callbacks:
                response = self.client.post(self.url, {"name": name})
                self.assertEqual(response.status_code, 400)
                self.assertIn("name", response.context["form"].errors)
                self.assertEqual(callbacks, [])
        self.client.force_login(self.member)
        self.assertNotContains(self.client.get(self.detail), f'href="{self.url}"')
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url, {"name": "Forbidden"}).status_code, 404)
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.owner)
        self.assertEqual(csrf_client.post(self.url, {"name": "Forbidden"}).status_code, 403)
        self.group.refresh_from_db()
        self.assertEqual(self.group.name, "Opening Club")
