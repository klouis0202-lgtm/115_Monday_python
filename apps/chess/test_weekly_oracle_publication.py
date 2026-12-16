from datetime import date, datetime
from unittest.mock import patch
from uuid import uuid4
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings

from .models import Challenge, GroupApplication, GroupTrialEmail, RoomGroup
from .tasks import process_trial_email
from .weekly_oracle import settle_trial_weeks, track_trial_week


TAIPEI = ZoneInfo("Asia/Taipei")
START = date(2026, 12, 13)
CUTOFF = datetime(2026, 12, 19, 18, tzinfo=TAIPEI)
WEEK_END = datetime(2026, 12, 20, tzinfo=TAIPEI)


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class WeeklyOraclePublicationTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.owner = users.create_user(username="weekly-owner", email="owner@example.com")
        self.member = users.create_user(username="weekly-member", email="member@example.com")
        self.outside = users.create_user(username="weekly-outsider", email="outsider@example.com")
        self.group = RoomGroup.objects.create(owner=self.owner, name="Oracle Group")
        self.membership = GroupApplication.objects.create(
            group=self.group, applicant=self.member, status=GroupApplication.Status.APPROVED,
        )
        self.board = track_trial_week(self.group, CUTOFF)
        self.fixed_url = f"/chess/group/{self.group.pk}/oracle-weeks/{START.isoformat()}/"

    def trial(self, total=None, *, name="Current Player"):
        standings = None if total is None else [{"player_id": self.member.pk, "name": name, "total": total}]
        return Challenge.objects.create(
            group=self.group, host=self.owner, reveal_at=CUTOFF, invitation_key=uuid4(),
            scoring_version="2", standings=standings,
        )

    # spectra-scenario: blind-chess-challenges / The weekly board averages eligible trials / Four trials yield a weekly score of 90
    def test_home_renders_current_averages(self):
        for total in (80, 85, 95, 100):
            self.trial(total)
        self.trial()
        self.client.force_login(self.member)
        with patch("apps.chess.weekly_oracle.timezone.now", return_value=CUTOFF):
            home = self.client.get(f"/chess/group/{self.group.pk}/")
        self.assertContains(home, "Current Player")
        self.assertContains(home, '<td class="weekly-score">90</td>', html=True)
        self.assertContains(home, '<td class="weekly-count">4</td>', html=True)

    # spectra-scenario: blind-chess-challenges / Email follows final publication
    def test_published_board_queues_one_email_per_member_and_is_private(self):
        trial = self.trial()
        with patch("apps.chess.weekly_oracle.timezone.now", return_value=WEEK_END):
            self.client.force_login(self.member)
            self.assertEqual(settle_trial_weeks(), 0)
            self.assertFalse(GroupTrialEmail.objects.exists())
            self.assertContains(self.client.get(self.fixed_url), 'data-board-state="pending"')

            trial.standings = [{"player_id": self.member.pk, "name": "Published Player", "total": 80}]
            trial.save(update_fields=["standings"])
            self.assertEqual(settle_trial_weeks(), 1)
            self.assertEqual(settle_trial_weeks(), 0)
            self.assertEqual(
                set(GroupTrialEmail.objects.values_list("recipient_id", flat=True)),
                {self.owner.pk, self.member.pk},
            )
            self.assertContains(self.client.get(self.fixed_url), "Published Player")
            self.client.force_login(self.outside)
            self.assertEqual(self.client.get(self.fixed_url).status_code, 404)

            self.membership.status = GroupApplication.Status.REMOVED
            self.membership.save(update_fields=["status"])
            self.client.force_login(self.member)
            self.assertEqual(self.client.get(self.fixed_url).status_code, 404)
            process_trial_email()
            process_trial_email()
        self.assertEqual([message.to for message in mail.outbox], [[self.owner.email]])
        self.assertIn(self.fixed_url, mail.outbox[0].body)
        self.assertIn("2026/12/13", mail.outbox[0].body)
        self.assertIn("2026/12/19", mail.outbox[0].body)

    # spectra-scenario: blind-chess-challenges / An empty week generates no mail
    def test_empty_board_publishes_without_mail(self):
        self.client.force_login(self.owner)
        with patch("apps.chess.weekly_oracle.timezone.now", return_value=WEEK_END):
            self.assertEqual(settle_trial_weeks(), 1)
            self.assertContains(self.client.get(self.fixed_url), 'data-board-state="empty"')
        self.assertEqual(GroupTrialEmail.objects.count(), 0)
