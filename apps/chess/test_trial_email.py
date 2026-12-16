from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.contrib.sites.models import Site
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.email_backend import ResendDeliveryError

from .challenge_sessions import open_challenge
from .models import ChallengeAnswer, GroupApplication, GroupTrialEmail, RoomGroup, STARTING_FEN


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class TrialEmailTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.host = users.create_user(username="trial-host", email="host@example.com")
        cls.players = [
            users.create_user(username=f"player-{name}", email=f"{name}@example.com")
            for name in "abcd"
        ]
        cls.group = RoomGroup.objects.create(owner=cls.host, name="Mail trial group")
        for player in cls.players:
            GroupApplication.objects.create(
                group=cls.group, applicant=player, status=GroupApplication.Status.APPROVED,
            )
        Site.objects.filter(pk=1).update(domain="chess.example.org")
        Site.objects.clear_cache()
        cls.cutoff = datetime(2027, 1, 3, 11, tzinfo=UTC)

    def create_trial(self, opened_at):
        positions = [
            SimpleNamespace(position_key=str(number), analysis=SimpleNamespace(
                history_fen=STARTING_FEN, history_moves=[], result=[{"move": "e2e4"}],
            ))
            for number in range(5)
        ]
        with (
            patch("apps.chess.challenge_sessions.ready_positions", return_value=positions),
            patch("apps.chess.challenge_sessions.timezone.now", return_value=opened_at),
        ):
            return open_challenge(
                self.host, group=self.group, name="Scheduled test", reveal_at=self.cutoff,
                invitees=[self.host, *self.players[:3]],
                invitation_key=uuid4(),
            )

    def process_at(self, now):
        from .trial_email import deliver_trial_emails

        with patch("apps.chess.trial_email.timezone.now", return_value=now):
            deliver_trial_emails()

    # spectra-scenario: blind-chess-challenges / Only eligible invitees receive mail
    def test_invites_then_reminds_only_current_incomplete_invitee(self):
        opened_at = self.cutoff - timedelta(hours=2)
        trial = self.create_trial(opened_at)
        self.process_at(opened_at)
        self.assertEqual([message.to for message in mail.outbox], [["a@example.com"], ["b@example.com"], ["c@example.com"]])
        for message in mail.outbox:
            self.assertIn("Scheduled test", message.body)
            self.assertIn("19:00", message.body)
            self.assertIn(
                "https://chess.example.org" + reverse("chess:challenge-play", args=[trial.public_id]),
                message.body,
            )
        ChallengeAnswer.objects.bulk_create([
            ChallengeAnswer(question=question, player=self.players[1], move="e2e4")
            for question in trial.questions.all()
        ])
        GroupApplication.objects.filter(group=self.group, applicant=self.players[2]).update(
            status=GroupApplication.Status.REMOVED,
        )
        self.process_at(self.cutoff - timedelta(minutes=31))
        self.assertEqual(len(mail.outbox), 3)
        self.process_at(self.cutoff - timedelta(minutes=30))
        self.assertCountEqual([message.to for message in mail.outbox[3:]], [["a@example.com"], ["host@example.com"]])

    # spectra-scenario: blind-chess-challenges / The trial opens within the reminder window
    def test_short_trial_sends_invites_only(self):
        opened_at = self.cutoff - timedelta(minutes=15)
        trial = self.create_trial(opened_at)
        self.process_at(opened_at)
        self.assertEqual(GroupTrialEmail.objects.filter(challenge=trial, kind="reminder").count(), 0)
        self.assertEqual(len(mail.outbox), 3)

    # spectra-scenario: blind-chess-challenges / A background worker repeats a delivery attempt
    def test_retry_reuses_delivery_key_and_never_sends_after_cutoff_or_deletion(self):
        opened_at = self.cutoff - timedelta(minutes=15)
        trial = self.create_trial(opened_at)
        keys = []

        def send(message):
            keys.append(message.resend_idempotency_key)
            if message.to == ["a@example.com"] and len(keys) == 1:
                raise ResendDeliveryError("timeout")
            return 1

        with patch("apps.chess.trial_email.EmailMessage.send", autospec=True, side_effect=send) as sender:
            with self.assertLogs("apps.chess.trial_email"):
                self.process_at(opened_at)
            self.assertEqual(sender.call_count, 3)
            self.process_at(opened_at + timedelta(minutes=5))
            self.assertEqual(sender.call_count, 4)
            self.assertEqual(keys[0], keys[-1])
            self.process_at(opened_at + timedelta(minutes=10))
            self.assertEqual(sender.call_count, 4)
            trial.delete()
            expired = self.create_trial(opened_at)
            self.process_at(self.cutoff)
            self.assertEqual(sender.call_count, 4)
            self.assertFalse(GroupTrialEmail.objects.filter(challenge=expired, finished_at__isnull=True).exists())

    # spectra-scenario: blind-chess-challenges / A background worker repeats a delivery attempt
    def test_an_ambiguous_attempt_is_not_repeated_outside_the_safe_window(self):
        opened_at = self.cutoff - timedelta(days=2)
        trial = self.create_trial(opened_at)
        GroupTrialEmail.objects.filter(challenge=trial, kind="invitation").update(started_at=opened_at)
        with (
            patch("apps.chess.trial_email.EmailMessage.send") as sender,
            self.assertLogs("apps.chess.trial_email", level="WARNING"),
        ):
            self.process_at(opened_at + timedelta(hours=24))
        sender.assert_not_called()
        self.assertEqual(
            GroupTrialEmail.objects.filter(challenge=trial, kind="invitation", finished_at__isnull=False).count(),
            3,
        )
