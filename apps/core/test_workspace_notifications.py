from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import DatabaseError
from django.test import Client, TestCase
from django.urls import reverse

from apps.chess.models import GroupApplication, RoomGroup

from .models import WorkspaceNotification


class WorkspaceNotificationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.admin = users.create_user(username="reviewer")
        cls.player = users.create_user(username="applicant")
        cls.group = RoomGroup.objects.create(owner=cls.admin, name="Group")
        cls.application = GroupApplication.objects.create(group=cls.group, applicant=cls.player)
        cls.notice = WorkspaceNotification.objects.create(
            recipient=cls.admin, application=cls.application,
            kind=WorkspaceNotification.Kind.GROUP_APPLICATION, summary="New application",
        )

    def setUp(self):
        self.client.force_login(self.admin)
        self.url = "/workspace/notifications/"

    # spectra-scenario: workspace-notifications / New application notifies the administrator
    def test_only_recipient_can_get_and_mark_notification(self):
        response = self.client.get(self.url)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(response.json()["items"][0]["url"], reverse("chess:group-detail", args=[self.group.pk]) + "#group-applications")
        self.client.force_login(self.player)
        self.assertEqual(self.client.get(self.url).json()["items"], [])
        self.client.post(self.url, {"ids": [self.notice.pk]})
        self.notice.refresh_from_db()
        self.assertIsNone(self.notice.read_at)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 401)

    # spectra-scenario: workspace-notifications / Opening the panel clears the displayed unread notifications
    def test_marking_displayed_notifications_read_does_not_review_application(self):
        workspace = reverse("core:workspace")
        self.assertTrue(self.client.get(workspace).context["has_unread_notifications"])
        items = self.client.get(self.url).json()["items"]
        response = self.client.post(self.url, {"ids": [item["id"] for item in items]})
        self.assertFalse(response.json()["unread"])
        self.assertFalse(self.client.get(workspace).context["has_unread_notifications"])
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, GroupApplication.Status.PENDING)

    # spectra-scenario: workspace-notifications / A new notification arrives while reading
    def test_marking_displayed_notifications_leaves_later_ones_unread(self):
        items = self.client.get(self.url).json()["items"]
        later = WorkspaceNotification.objects.create(
            recipient=self.admin, kind=WorkspaceNotification.Kind.GROUP_APPLICATION, summary="Later application"
        )
        self.assertTrue(self.client.post(self.url, {"ids": [item["id"] for item in items]}).json()["unread"])
        later.refresh_from_db()
        self.assertIsNone(later.read_at)
        self.notice.refresh_from_db()
        self.assertIsNotNone(self.notice.read_at)

    def test_deleted_group_keeps_summary_and_removes_link(self):
        self.group.delete()
        item = self.client.get(self.url).json()["items"][0]
        self.assertEqual(item["summary"], "New application")
        self.assertIsNone(item["url"])

    def test_mark_read_requires_csrf_and_valid_ids(self):
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.admin)
        self.assertEqual(protected.post(self.url, {"ids": [self.notice.pk]}).status_code, 403)
        self.assertEqual(self.client.post(self.url, {"ids": ["9999999999999999999999999"]}).status_code, 400)

    def test_read_error_leaves_notifications_unread(self):
        with patch.object(WorkspaceNotification.objects, "filter", side_effect=DatabaseError):
            with self.assertLogs("apps.core.notifications"):
                self.assertEqual(self.client.get(self.url).status_code, 503)
        self.notice.refresh_from_db()
        self.assertIsNone(self.notice.read_at)
