from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import DatabaseError, IntegrityError, transaction
from django.templatetags.static import static
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from apps.core.models import WorkspaceNotification

from .models import GroupApplication, Room, RoomGroup


class GroupCodeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = get_user_model().objects.create_user(username="group-owner")
        cls.other = get_user_model().objects.create_user(username="group-other")

    # spectra-scenario: group-membership / Creating a group always generates its code
    def test_code_is_generated_and_visible_only_to_admin(self):
        self.client.force_login(self.owner)
        url = reverse("chess:group-create")
        response = self.client.post(url, {"name": "Study group", "join_code": "CUSTOM234567"})
        group = RoomGroup.objects.get(name="Study group")
        self.assertEqual(group.owner, self.owner)
        self.assertRegex(group.join_code, r"^[23456789ABCDEFGHJKMNPQRSTUVWXYZ]{12}$")
        self.assertNotEqual(group.join_code, "CUSTOM234567")
        detail = reverse("chess:group-detail", args=[group.pk])
        self.assertRedirects(response, detail)
        self.assertContains(self.client.get(detail), group.join_code)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(detail).status_code, 404)

    def test_code_collision_retries_without_creating_duplicate_groups(self):
        RoomGroup.objects.create(owner=self.other, name="Earlier", join_code="222222222222")
        self.client.force_login(self.owner)
        with patch("apps.chess.views.new_group_code", side_effect=["222222222222", "333333333333"]):
            response = self.client.post(reverse("chess:group-create"), {"name": "New group"})
        group = RoomGroup.objects.get(owner=self.owner)
        self.assertRedirects(response, reverse("chess:group-detail", args=[group.pk]))
        self.assertEqual(group.join_code, "333333333333")

    def test_database_rejects_missing_codes(self):
        for value in ("", None):
            with self.subTest(value=value), self.assertRaises(IntegrityError), transaction.atomic():
                RoomGroup.objects.create(owner=self.owner, name="Invalid", join_code=value)


class GroupApplicationConstraintTests(TestCase):
    def test_only_one_active_application_per_group_and_player(self):
        from .models import GroupApplication

        users = get_user_model().objects
        owner = users.create_user(username="owner")
        first = users.create_user(username="first")
        second = users.create_user(username="second")
        group = RoomGroup.objects.create(name="Group", owner=owner)
        other_group = RoomGroup.objects.create(name="Other", owner=owner)
        applications = GroupApplication.objects
        status = GroupApplication.Status
        applications.create(group=group, applicant=first, status=status.REJECTED)
        applications.create(group=group, applicant=first, status=status.APPROVED)
        with self.assertRaises(IntegrityError), transaction.atomic():
            applications.create(group=group, applicant=first)
        applications.create(group=group, applicant=second)
        applications.create(group=other_group, applicant=first)
        self.assertEqual(applications.count(), 4)


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                                    "LOCATION": "group-membership-tests"}})
class GroupApplicationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.owner = users.create_user(username="administrator")
        cls.player = users.create_user(username="applicant")
        cls.other = users.create_user(username="outsider")
        cls.group = RoomGroup.objects.create(owner=cls.owner, name="Study group")

    def setUp(self):
        cache.clear()
        self.client.force_login(self.player)
        self.url = reverse("chess:group-list")

    def submit(self, code=None):
        return self.client.post(self.url, {"join_code": self.group.join_code if code is None else code})

    # spectra-scenario: group-membership / Repeated application stays pending once
    # spectra-scenario: workspace-notifications / New application notifies the administrator
    def test_repeating_valid_code_creates_one_pending_application_and_notification(self):
        from .models import GroupApplication

        self.assertRedirects(self.submit(" " + self.group.join_code.lower() + " "), self.url)
        self.assertRedirects(self.submit(), self.url)
        application = GroupApplication.objects.get()
        self.assertEqual(application.status, GroupApplication.Status.PENDING)
        self.assertEqual(application.applicant, self.player)
        self.assertEqual(application.group, self.group)
        notification = WorkspaceNotification.objects.get()
        self.assertEqual(notification.recipient, self.owner)
        self.assertEqual(notification.application, application)
        self.assertNotContains(self.client.get(self.url), self.group.name)

    def test_invalid_and_rate_limited_codes_create_no_application(self):
        for _ in range(10):
            self.assertEqual(self.submit("222222222222").status_code, 400)
        self.assertEqual(self.submit().status_code, 429)
        self.assertFalse(self.group.applications.exists())
        self.assertFalse(WorkspaceNotification.objects.exists())

    def test_owner_and_approved_member_cannot_apply_again(self):
        from .models import GroupApplication

        self.client.force_login(self.owner)
        self.assertRedirects(self.submit(), self.url)
        self.assertFalse(self.group.applications.exists())
        GroupApplication.objects.create(
            group=self.group, applicant=self.player, status=GroupApplication.Status.APPROVED
        )
        self.client.force_login(self.player)
        self.assertRedirects(self.submit(), self.url)
        self.assertEqual(self.group.applications.count(), 1)
        self.assertFalse(WorkspaceNotification.objects.exists())

    def test_notification_failure_rolls_back_application(self):
        with patch.object(WorkspaceNotification.objects, "create", side_effect=DatabaseError):
            with self.assertLogs("apps.chess.views"):
                self.assertEqual(self.submit().status_code, 503)
        self.assertFalse(self.group.applications.exists())

    def review_url(self, application):
        return reverse("chess:group-application-review", args=[self.group.pk, application.pk])

    # spectra-scenario: group-membership / Administrator approves or rejects
    # spectra-scenario: workspace-notifications / Review outcome notifies the applicant
    def test_owner_can_reject_then_approve_a_fresh_application(self):
        self.submit()
        first = self.group.applications.get()
        self.client.force_login(self.owner)
        detail = reverse("chess:group-detail", args=[self.group.pk])
        self.assertContains(self.client.get(detail), self.review_url(first))
        self.assertRedirects(self.client.post(self.review_url(first), {"decision": "rejected"}), detail + "#group-applications")
        self.client.post(self.review_url(first), {"decision": "approved"})
        first.refresh_from_db()
        self.assertEqual(first.status, GroupApplication.Status.REJECTED)
        self.client.force_login(self.player)
        self.submit()
        second = self.group.applications.exclude(pk=first.pk).get()
        self.client.force_login(self.owner)
        self.client.post(self.review_url(second), {"decision": "approved"})
        self.client.post(self.review_url(second), {"decision": "approved"})
        second.refresh_from_db()
        self.assertEqual(second.status, GroupApplication.Status.APPROVED)
        self.assertCountEqual(
            WorkspaceNotification.objects.filter(recipient=self.player).values_list("kind", flat=True),
            [WorkspaceNotification.Kind.APPLICATION_APPROVED, WorkspaceNotification.Kind.APPLICATION_REJECTED],
        )

    # spectra-scenario: group-membership / Non-administrator tries to review
    def test_review_enforces_administrator_and_csrf(self):
        self.submit()
        application = self.group.applications.get()
        url = self.review_url(application)
        self.assertEqual(self.client.post(url, {"decision": "approved"}).status_code, 404)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url, {"decision": "approved"}).status_code, 404)
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.owner)
        self.assertEqual(protected.post(url, {"decision": "approved"}).status_code, 403)
        application.refresh_from_db()
        self.assertEqual(application.status, GroupApplication.Status.PENDING)

    def test_review_notification_failure_rolls_back_decision(self):
        self.submit()
        application = self.group.applications.get()
        self.client.force_login(self.owner)
        with patch.object(WorkspaceNotification.objects, "create", side_effect=DatabaseError):
            with self.assertLogs("apps.chess.views"):
                self.assertEqual(self.client.post(self.review_url(application), {"decision": "approved"}).status_code, 302)
        application.refresh_from_db()
        self.assertEqual(application.status, GroupApplication.Status.PENDING)

    # spectra-scenario: group-membership / Approval changes group visibility
    # spectra-scenario: group-membership / Membership does not grant room or management access
    def test_approval_exposes_group_but_not_rooms_or_administration(self):
        room = Room.objects.create(group=self.group, owner=self.owner, name="Private room", code="PRIVATE")
        self.submit()
        application = self.group.applications.get()
        detail = reverse("chess:group-detail", args=[self.group.pk])
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.assertNotContains(self.client.get(self.url), detail)

        self.client.force_login(self.owner)
        self.client.post(self.review_url(application), {"decision": "approved"})
        self.client.force_login(self.player)
        self.assertContains(self.client.get(self.url, {"q": "Study"}), detail)
        self.assertNotContains(self.client.get(self.url, {"q": "unmatched"}), detail)
        member_page = self.client.get(detail)
        self.assertContains(member_page, self.group.name)
        self.assertContains(member_page, f'id="group-code" readonly value="{self.group.join_code}"')
        self.assertContains(member_page, "data-copy-group-code")
        self.assertContains(member_page, f'src="{static("chess/js/group_code.js")}"')
        self.assertNotContains(member_page, 'id="group-applications"')
        self.assertNotContains(member_page, room.name)
        rooms = self.client.get(reverse("chess:group-room-list-data", args=[self.group.pk]))
        self.assertEqual(rooms.status_code, 200)
        self.assertEqual(rooms.json()["items"], [])
        self.assertEqual(self.client.get(reverse("chess:room-detail", args=[room.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("chess:group-delete", args=[self.group.pk])).status_code, 404)
        response = self.client.post(reverse("chess:room-create"), {
            "name": "New room", "group": self.group.pk,
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Room.objects.get(name="New room").owner, self.player)
