from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Event
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db import DatabaseError, connections, transaction
from django.test import Client, TestCase, TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse

from apps.chess.models import GroupApplication, GroupChatMessage, RoomGroup

from . import tasks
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

    # spectra-scenario: workspace-notifications / Opening the panel and selecting a notification have different effects
    # spectra-scenario: workspace-notifications / A notification without a destination can be marked read
    def test_selecting_notifications_does_not_review_application(self):
        workspace = reverse("core:workspace")
        second = WorkspaceNotification.objects.create(
            recipient=self.admin, kind=WorkspaceNotification.Kind.APPLICATION_REJECTED, summary="Status only",
        )
        self.assertTrue(self.client.get(workspace).context["has_unread_notifications"])
        items = self.client.get(self.url).json()["items"]
        self.assertTrue(all(item["unread"] for item in items))
        self.notice.refresh_from_db()
        self.assertIsNone(self.notice.read_at)
        self.assertEqual(self.client.post(self.url, {"ids": [self.notice.pk, second.pk]}).status_code, 400)
        response = self.client.post(self.url, {"ids": [self.notice.pk]})
        self.assertEqual(response.json(), {"unread": True, "marked_read": True})
        self.assertEqual(self.client.post(self.url, {"ids": [self.notice.pk]}).json(), response.json())
        self.assertIsNone(next(item for item in items if item["id"] == str(second.pk))["url"])
        self.assertEqual(self.client.post(self.url, {"ids": [second.pk]}).json(),
                         {"unread": False, "marked_read": True})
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

    # spectra-scenario: workspace-notifications / Both unread and read notifications expire
    def test_five_day_boundary_and_cleanup_preserve_related_records(self):
        monday = datetime(2026, 12, 14, 9, tzinfo=UTC)
        saturday = monday + timedelta(days=5)
        WorkspaceNotification.objects.filter(pk=self.notice.pk).update(created_at=monday)
        read = WorkspaceNotification.objects.create(
            recipient=self.admin, kind=WorkspaceNotification.Kind.APPLICATION_APPROVED, summary="Old read item",
        )
        WorkspaceNotification.objects.filter(pk=read.pk).update(created_at=monday, read_at=saturday - timedelta(seconds=1))
        with patch("django.utils.timezone.now", return_value=saturday - timedelta(microseconds=1)):
            self.assertEqual(len(self.client.get(self.url).json()["items"]), 2)
            self.assertEqual(tasks.delete_expired_workspace_notifications.run(), 0)
        with patch("django.utils.timezone.now", return_value=saturday):
            self.assertEqual(self.client.get(self.url).json(), {"items": [], "unread": False})
            self.assertEqual(self.client.get(self.url, {"status": "1"}).json(), {"unread": False})
            self.assertFalse(self.client.get(reverse("core:workspace")).context["has_unread_notifications"])
            self.assertEqual(self.client.post(self.url, {"ids": [self.notice.pk]}).json(),
                             {"unread": False, "marked_read": False})
            self.assertEqual(tasks.delete_expired_workspace_notifications.run(), 2)
            self.assertEqual(tasks.delete_expired_workspace_notifications.run(), 0)
        self.assertFalse(WorkspaceNotification.objects.filter(pk__in=(self.notice.pk, read.pk)).exists())
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, GroupApplication.Status.PENDING)


class WorkspaceChatNotificationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.owner = users.create_user(username="chat-owner")
        cls.player = users.create_user(username="chat-player")
        cls.other = users.create_user(username="chat-other")
        cls.group = RoomGroup.objects.create(owner=cls.owner, name="A")
        cls.second = RoomGroup.objects.create(owner=cls.owner, name="B")
        cls.membership = GroupApplication.objects.create(
            group=cls.group, applicant=cls.player, status=GroupApplication.Status.APPROVED,
        )
        GroupApplication.objects.create(
            group=cls.second, applicant=cls.player, status=GroupApplication.Status.APPROVED,
        )

    def send(self, group, author, request_id=None):
        self.client.force_login(author)
        result = self.client.post(
            reverse("chess:group-chat", args=[group.pk]),
            {"request_id": request_id or uuid4(), "text": "private chat content"},
        )
        self.assertIn(result.status_code, (200, 201))
        return result.json()

    # spectra-scenario: workspace-notifications / Several messages from the same group produce one unread entry
    def test_unread_is_grouped_and_visible_only_to_other_current_members(self):
        request_id = uuid4()
        self.send(self.group, self.owner, request_id)
        self.send(self.group, self.owner, request_id)
        self.send(self.group, self.owner)
        self.send(self.second, self.owner)
        url = reverse("core:workspace-notifications")
        self.assertEqual(self.client.get(url).json()["items"], [])
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).json()["items"], [])
        self.client.force_login(self.player)
        self.assertEqual(self.client.get(url, {"status": "1"}).json(), {"unread": True})
        self.assertTrue(self.client.get(reverse("core:workspace")).context["has_unread_notifications"])
        entries = self.client.get(url).json()["items"]
        self.assertEqual(len(entries), 2)
        self.assertNotIn("private chat content", str(entries))
        self.assertEqual(
            {entry["url"] for entry in entries},
            {reverse("chess:group-detail", args=[group.pk]) + "#group-chat" for group in (self.group, self.second)},
        )
        for entry in entries:
            result = self.client.post(url, {"versions": [f"{entry['id']}:{entry['version']}"]})
        self.assertFalse(result.json()["unread"])
        WorkspaceNotification.objects.filter(chat_group=self.second).delete()
        GroupApplication.objects.filter(pk=self.membership.pk).update(status=GroupApplication.Status.REMOVED)
        self.send(self.group, self.owner)
        self.client.force_login(self.player)
        self.assertEqual(self.client.get(url).json(), {"items": [], "unread": False})
        self.assertFalse(self.client.get(reverse("core:workspace")).context["has_unread_notifications"])
        self.assertEqual(WorkspaceNotification.objects.filter(chat_group=self.group).count(), 1)

    # spectra-scenario: workspace-notifications / A chat notification updates before acknowledgement
    def test_previous_version_does_not_clear_new_chat(self):
        self.send(self.group, self.player)
        self.client.force_login(self.owner)
        url = reverse("core:workspace-notifications")
        earlier = self.client.get(url).json()["items"][0]
        latest = self.send(self.group, self.player)
        self.client.force_login(self.owner)
        old_ack = f"{earlier['id']}:{earlier['version']}"
        self.assertEqual(self.client.post(url, {"ids": [earlier["id"]]}).json(),
                         {"unread": True, "marked_read": False})
        self.assertEqual(self.client.post(url, {"versions": [old_ack]}).json(),
                         {"unread": True, "marked_read": False})
        entry = self.client.get(url).json()["items"][0]
        self.assertEqual(entry["id"], earlier["id"])
        self.assertEqual(entry["version"], latest["id"])
        self.assertFalse(self.client.post(url, {"versions": [f"{entry['id']}:{entry['version']}"]}).json()["unread"])

    # spectra-scenario: workspace-notifications / Grouped chat receives another message before expiration
    def test_grouped_chat_expires_five_days_after_latest_message(self):
        monday = datetime(2026, 12, 14, 9, tzinfo=UTC)
        wednesday = monday + timedelta(days=2)
        with patch("django.utils.timezone.now", return_value=monday):
            self.send(self.group, self.owner)
        notice = WorkspaceNotification.objects.get(chat_group=self.group)
        with patch("django.utils.timezone.now", return_value=wednesday):
            self.send(self.group, self.owner)
        notice.refresh_from_db()
        self.assertEqual(notice.created_at, wednesday)
        url = reverse("core:workspace-notifications")
        self.client.force_login(self.player)
        with patch("django.utils.timezone.now", return_value=monday + timedelta(days=5)):
            self.assertEqual(tasks.delete_expired_workspace_notifications.run(), 0)
            self.assertEqual(self.client.get(url).json()["items"][0]["id"], str(notice.pk))
        with patch("django.utils.timezone.now", return_value=wednesday + timedelta(days=5)):
            self.assertEqual(tasks.delete_expired_workspace_notifications.run(), 1)
            self.assertEqual(self.client.get(url).json(), {"items": [], "unread": False})
        self.assertEqual(GroupChatMessage.objects.filter(group=self.group).count(), 2)


class NotificationCleanupConcurrencyTests(TransactionTestCase):
    @skipUnlessDBFeature("has_select_for_update_skip_locked")
    def test_cleanup_leaves_a_notification_being_refreshed_by_chat(self):
        now = datetime(2026, 12, 19, 9, tzinfo=UTC)
        member = get_user_model().objects.create_user(username="recent-chat-member")
        group = RoomGroup.objects.create(owner=member, name="Ongoing chat")
        notice = WorkspaceNotification.objects.create(
            recipient=member, kind=WorkspaceNotification.Kind.GROUP_CHAT, summary="Chat",
            chat_group=group, chat_version=1,
        )
        WorkspaceNotification.objects.filter(pk=notice.pk).update(created_at=now - timedelta(days=5))
        locked, release = Event(), Event()

        def refresh_notice():
            try:
                with transaction.atomic():
                    updated = WorkspaceNotification.objects.select_for_update().get(pk=notice.pk)
                    locked.set()
                    if not release.wait(10):
                        raise TimeoutError("Cleanup did not release the test notification")
                    updated.created_at = now
                    updated.chat_version = 2
                    updated.save(update_fields=["created_at", "chat_version"])
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=1) as pool, patch("django.utils.timezone.now", return_value=now):
            refresh = pool.submit(refresh_notice)
            try:
                self.assertTrue(locked.wait(10))
                self.assertEqual(tasks.delete_expired_workspace_notifications.run(), 0)
            finally:
                release.set()
            refresh.result(timeout=10)
            self.assertEqual(tasks.delete_expired_workspace_notifications.run(), 0)
        notice.refresh_from_db()
        self.assertEqual(notice.chat_version, 2)
