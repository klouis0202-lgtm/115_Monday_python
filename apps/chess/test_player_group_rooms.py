from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import UserProfile

from .models import Game, GroupApplication, Room, RoomGroup, SpecialRule
from .room_cache import room_list_key, room_list_version


@override_settings(CACHES={
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "player-group-rooms"},
})
class PlayerGroupRoomTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.admin = users.create_user(username="group-admin")
        cls.member = users.create_user(username="group-member", email="private@example.com")
        cls.pending = users.create_user(username="group-pending")
        cls.rejected = users.create_user(username="group-rejected")
        cls.outside = users.create_user(username="group-outside")
        cls.group = RoomGroup.objects.create(name="Study group", owner=cls.admin)
        cls.other_group = RoomGroup.objects.create(name="Private", owner=cls.outside)
        for user, status in (
            (cls.member, GroupApplication.Status.APPROVED),
            (cls.pending, GroupApplication.Status.PENDING),
            (cls.rejected, GroupApplication.Status.REJECTED),
        ):
            GroupApplication.objects.create(group=cls.group, applicant=user, status=status)
        UserProfile.objects.create(user=cls.admin, display_name="Public Admin")
        UserProfile.objects.create(user=cls.member, display_name="Public Member")
        UserProfile.objects.create(user=cls.pending, display_name="Pending Name")
        UserProfile.objects.create(user=cls.rejected, display_name="Rejected Name")

    def setUp(self):
        cache.clear()
        self.detail = reverse("chess:group-detail", args=[self.group.pk])

    # spectra-scenario: analysis-room-creation / Member creates from a group page
    def test_admin_and_member_create_their_own_rooms_from_the_group(self):
        url = reverse("chess:group-room-create", args=[self.group.pk])
        for player in (self.admin, self.member):
            with self.subTest(player=player):
                self.client.force_login(player)
                self.assertContains(self.client.get(self.detail), f'href="{url}"')
                form_page = self.client.get(url)
                self.assertContains(form_page, self.group.name)
                self.assertNotContains(form_page, 'name="code"')
                response = self.client.post(url, {"name": "From group", "group": self.other_group.pk})
                room = Room.objects.get(owner=player, name="From group")
                self.assertRedirects(response, reverse("chess:room-detail", args=[room.pk]))
                self.assertEqual(room.owner, player)
                self.assertEqual(room.group, self.group)

    # spectra-scenario: analysis-room-creation / Unauthorized or forged group selection
    def test_unapproved_users_cannot_create_in_the_group(self):
        direct_url = reverse("chess:group-room-create", args=[self.group.pk])
        payload = {"name": "Forged", "group": self.group.pk}
        for player in (self.outside, self.pending, self.rejected):
            with self.subTest(player=player):
                self.client.force_login(player)
                self.assertEqual(self.client.get(direct_url).status_code, 404)
                self.assertEqual(self.client.post(direct_url, payload).status_code, 404)
                self.assertEqual(self.client.post(reverse("chess:room-create"), payload).status_code, 400)
        self.assertFalse(Room.objects.filter(name="Forged").exists())

    def test_general_form_supports_personal_and_joined_group_rooms(self):
        self.client.force_login(self.member)
        url = reverse("chess:room-create")
        for name, group_id in (("Personal room", None), ("Group room", self.group.pk)):
            response = self.client.post(url, {"name": name, "group": group_id or ""})
            self.assertEqual(response.status_code, 302)
            self.assertEqual(Room.objects.get(name=name).group_id, group_id)

    # spectra-scenario: ajax-list-data / Approved member sees only owned group rooms
    # spectra-scenario: ajax-list-data / Group access
    # spectra-scenario: ajax-list-data / Unauthorized group
    def test_group_list_is_private_to_each_room_owner_even_with_cached_results(self):
        url = reverse("chess:group-room-list-data", args=[self.group.pk])
        for player, code in ((self.admin, "ownerroom"), (self.member, "memberroom")):
            Room.objects.create(group=self.group, owner=player, name=code, code=code)
        for player, code in ((self.member, "memberroom"), (self.admin, "ownerroom")):
            self.client.force_login(player)
            for _ in range(2):
                response = self.client.get(url, {"page": 1})
                self.assertEqual(response.status_code, 200)
                self.assertEqual([item["code"] for item in response.json()["items"]], [code])
        for player in (self.member, self.pending, self.rejected, self.outside):
            cache.set(room_list_key(player.pk, room_list_version(player.pk), self.group.pk, "", 1), {"private": True})
        self.group.applications.filter(applicant=self.member).delete()
        for player in (self.member, self.pending, self.rejected, self.outside):
            self.client.force_login(player)
            response = self.client.get(url, {"page": 1})
            self.assertEqual(response.status_code, 404)
            self.assertNotContains(response, "private", status_code=404)

    def test_deleting_group_invalidates_each_affected_players_room_list(self):
        room = Room.objects.create(group=self.group, owner=self.member, name="Kept", code="keptroom")
        url = reverse("chess:room-list-data")
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(url).json()["items"][0]["group_name"], self.group.name)
        self.client.force_login(self.admin)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.post(reverse("chess:group-delete", args=[self.group.pk])).status_code, 200)
        self.client.force_login(self.member)
        self.assertIsNone(self.client.get(url).json()["items"][0]["group_name"])
        room.refresh_from_db()
        self.assertIsNone(room.group_id)

    # spectra-scenario: analysis-room-creation / Players find group creation in My Groups
    def test_group_creation_link_only_appears_in_my_groups(self):
        self.client.force_login(self.admin)
        create = reverse("chess:group-create")
        link = f'href="{create}"'
        self.assertContains(self.client.get(reverse("chess:group-list")), link)
        for name, args in (
            ("room-list", ()), ("room-create", ()), ("group-room-create", (self.group.pk,)),
        ):
            self.assertNotContains(self.client.get(reverse(f"chess:{name}", args=args)), link)
        response = self.client.post(create, {"name": "New group"})
        group = RoomGroup.objects.get(name="New group")
        self.assertRedirects(response, reverse("chess:group-detail", args=[group.pk]))

    # spectra-scenario: group-membership / Group roster shows public names and roles
    def test_roster_uses_public_names_and_limits_review_to_admin(self):
        review_url = reverse("chess:group-application-review", args=[
            self.group.pk, self.group.applications.get(applicant=self.pending).pk,
        ])
        for player in (self.admin, self.member):
            self.client.force_login(player)
            response = self.client.get(self.detail)
            self.assertEqual(response.context["administrator_name"], "Public Admin")
            self.assertEqual([member["name"] for member in response.context["members"]], ["Public Member"])
            self.assertNotContains(response, "private@example.com")
            self.assertNotContains(response, "Rejected Name")
            if player == self.admin:
                self.assertContains(response, review_url)
                self.assertContains(response, "Pending Name")
            else:
                self.assertNotContains(response, review_url)
                self.assertNotContains(response, "Pending Name")
        self.client.force_login(self.outside)
        self.assertEqual(self.client.get(self.detail).status_code, 404)

    # spectra-scenario: analysis-room-creation / Legacy form submission includes special rules
    def test_room_creation_ignores_old_special_rule_field_and_keeps_legacy_rooms(self):
        self.client.force_login(self.member)
        rule = SpecialRule.objects.create(code="test-hidden-rule", name="Hidden Rule")
        legacy = Room.objects.create(owner=self.member, name="Legacy", code="legacy")
        legacy.special_rules.add(rule)
        url = reverse("chess:room-create")
        self.assertNotContains(self.client.get(url), 'name="special_rules"')
        response = self.client.post(url, {"name": "New", "special_rules": [rule.pk]})
        room = Room.objects.get(name="New")
        self.assertRedirects(response, reverse("chess:room-detail", args=[room.pk]))
        self.assertFalse(room.special_rules.exists())
        self.assertNotContains(self.client.get(reverse("chess:room-detail", args=[legacy.pk])), rule.name)
        self.assertTrue(legacy.special_rules.filter(pk=rule.pk).exists())

    def removal_url(self, application, group=None):
        return reverse("chess:group-member-remove", args=[(group or self.group).pk, application.pk])

    # spectra-scenario: group-membership / Administrator removes an approved member
    def test_administrator_removes_member_but_keeps_their_rooms_and_games(self):
        application = self.group.applications.get(applicant=self.member)
        url = self.removal_url(application)
        room = Room.objects.create(group=self.group, owner=self.member, name="Kept room", code="kept")
        game = Game.objects.create(room=room, name="Kept game", mode=Game.Mode.BOTH)
        listing = reverse("chess:group-room-list-data", args=[self.group.pk])
        create = reverse("chess:group-room-create", args=[self.group.pk])

        self.client.force_login(self.member)
        self.assertNotContains(self.client.get(self.detail), f'action="{url}"')
        self.assertEqual(self.client.get(listing).json()["total"], 1)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(self.detail), f'action="{url}"')
        with self.captureOnCommitCallbacks(execute=True):
            self.assertRedirects(self.client.post(url), self.detail + "#group-members")
        self.assertNotContains(self.client.get(self.detail), "Public Member")
        application.refresh_from_db()
        self.assertEqual(application.status, "removed")

        self.client.force_login(self.member)
        self.assertNotContains(self.client.get(reverse("chess:group-list")), f'href="{self.detail}"')
        for endpoint in (self.detail, listing, create):
            self.assertEqual(self.client.get(endpoint).status_code, 404)
        self.assertEqual(self.client.post(create, {"name": "Denied", "code": "denied"}).status_code, 404)
        self.assertContains(self.client.get(reverse("chess:room-detail", args=[room.pk])), room.name)
        self.assertContains(self.client.get(reverse("chess:game-detail", args=[game.pk])), game.name)

    # spectra-scenario: group-membership / An unauthorized or stale removal cannot revoke membership
    def test_remove_requires_group_administrator_a_matching_member_and_csrf(self):
        application = self.group.applications.get(applicant=self.member)
        url = self.removal_url(application)
        for player in (self.member, self.outside):
            self.client.force_login(player)
            self.assertEqual(self.client.post(url).status_code, 404)

        self.client.force_login(self.outside)
        self.assertEqual(self.client.post(self.removal_url(application, self.other_group)).status_code, 404)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 405)
        own = GroupApplication.objects.create(
            group=self.group, applicant=self.admin, status=GroupApplication.Status.APPROVED,
        )
        self.assertEqual(self.client.post(self.removal_url(own)).status_code, 404)
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.admin)
        self.assertEqual(protected.post(url).status_code, 403)
        for item in (application, own):
            item.refresh_from_db()
            self.assertEqual(item.status, GroupApplication.Status.APPROVED)

    # spectra-scenario: group-membership / A removed player applies again
    # spectra-scenario: group-membership / An unauthorized or stale removal cannot revoke membership
    def test_reapproved_member_is_immune_to_stale_removal_requests(self):
        application = self.group.applications.get(applicant=self.member)
        old_url = self.removal_url(application)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(old_url).status_code, 302)

        self.client.force_login(self.member)
        groups = reverse("chess:group-list")
        self.assertRedirects(self.client.post(groups, {"join_code": self.group.join_code}), groups)
        new_application = self.group.applications.exclude(pk=application.pk).get(applicant=self.member)
        self.assertEqual(new_application.status, GroupApplication.Status.PENDING)
        self.assertEqual(self.client.get(self.detail).status_code, 404)

        self.client.force_login(self.admin)
        review = reverse("chess:group-application-review", args=[self.group.pk, new_application.pk])
        self.assertEqual(self.client.post(review, {"decision": "approved"}).status_code, 302)
        self.assertEqual(self.client.post(old_url).status_code, 302)
        new_application.refresh_from_db()
        self.assertEqual(new_application.status, GroupApplication.Status.APPROVED)
        self.client.force_login(self.member)
        self.assertContains(self.client.get(self.detail), "Public Member")
