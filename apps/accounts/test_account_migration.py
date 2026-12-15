from unittest.mock import patch

from allauth.account.models import EmailAddress
from django.contrib.auth import SESSION_KEY, get_user_model
from django.contrib.auth.hashers import make_password
from django.core import mail
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import Client, TransactionTestCase, override_settings
from django.urls import reverse


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    ACCOUNT_RATE_LIMITS=False,
)
class AccountCutoverTests(TransactionTestCase):
    before = [("accounts", "0001_initial")]
    expanded = [("accounts", "0002_account_identifiers")]
    after = [("accounts", "0003_legacy_username_cutover")]

    def migrate(self, target):
        executor = MigrationExecutor(connection)
        executor.migrate(target)
        return executor.loader.project_state(target).apps

    def test_cutover_and_retry_preserve_credentials_and_classification(self):
        self.addCleanup(self.restore_migrations)
        old_apps = self.migrate(self.before)
        users = old_apps.get_model("auth", "User").objects
        old = users.create(username="old-player", password="original-hash")
        other = users.create(username="second-player")
        address = EmailAddress.objects.create(user_id=old.pk, email="rook@example.com", verified=True)
        old_apps.get_model("accounts", "UserProfile").objects.create(user_id=old.pk, display_name="Rook")

        expanded = self.migrate(self.expanded)
        profile = expanded.get_model("accounts", "UserProfile")
        self.assertFalse(profile.objects.get(user_id=old.pk).legacy_username_login)

        after = self.migrate(self.after)
        profile = after.get_model("accounts", "UserProfile")
        self.assertTrue(profile.objects.get(user_id=old.pk).legacy_username_login)
        self.assertTrue(profile.objects.get(user_id=other.pk).legacy_username_login)
        self.assertEqual(profile.objects.get(user_id=old.pk).display_name, "Rook")
        self.assertEqual(after.get_model("auth", "User").objects.get(pk=old.pk).password, "original-hash")
        self.assertTrue(EmailAddress.objects.get(pk=address.pk).verified)

        new = after.get_model("auth", "User").objects.create(username="new-player")
        new_profile = profile.objects.create(user_id=new.pk, private_username="p" * 242 + "@example.com")
        without_profile = after.get_model("auth", "User").objects.create(username="new-google-player")
        self.assertEqual(len(new_profile.private_username), 254)
        self.assertFalse(new_profile.legacy_username_login)

        self.migrate(self.expanded)
        after = self.migrate(self.after)
        profile = after.get_model("accounts", "UserProfile")
        self.assertTrue(profile.objects.get(user_id=old.pk).legacy_username_login)
        self.assertFalse(profile.objects.get(user_id=new.pk).legacy_username_login)
        self.assertFalse(profile.objects.filter(user_id=without_profile.pk).exists())

    def restore_migrations(self):
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())

    def test_deployed_entry_points_across_cutover_and_compatible_rollback(self):
        self.addCleanup(self.restore_migrations)
        old_apps = self.migrate(self.before)
        previous = old_apps.get_model("auth", "User").objects
        legacy_password = "Original-legacy-password-81"
        old = previous.create(username="legacy-rook", email="old@example.com", password=make_password(legacy_password))
        EmailAddress.objects.create(user_id=old.pk, email=old.email, verified=True, primary=True)
        unverified = previous.create(username="unverified-rook", email="unverified@example.com", password=make_password(legacy_password))
        EmailAddress.objects.create(user_id=unverified.pk, email=unverified.email, primary=True)
        without_email = previous.create(username="no-mail-rook", password=make_password(legacy_password))
        self.restore_migrations()

        main_url = reverse("account_login")
        legacy_url = reverse("accounts:legacy_login")
        verification_url = reverse("account_email_verification_sent")
        for route, identifier in ((main_url, old.email), (legacy_url, old.username)):
            client = Client()
            self.assertEqual(client.post(route, {"login": identifier, "password": legacy_password}).status_code, 302)
            self.assertEqual(client.session[SESSION_KEY], str(old.pk))
        for route, identifier in ((main_url, unverified.email), (legacy_url, unverified.username)):
            client = Client()
            response = client.post(route, {"login": identifier, "password": legacy_password})
            self.assertRedirects(response, verification_url, fetch_redirect_response=False)
            self.assertNotIn(SESSION_KEY, client.session)
        previous_mail_count = len(mail.outbox)
        client = Client()
        response = client.post(legacy_url, {"login": without_email.username, "password": legacy_password})
        self.assertRedirects(response, verification_url, fetch_redirect_response=False)
        self.assertNotIn(SESSION_KEY, client.session)
        self.assertEqual(len(mail.outbox), previous_mail_count)

        new_email, password = "rook@example.com", "PineStory83"
        client = Client()
        with patch("allauth.account.adapter.DefaultAccountAdapter.generate_email_verification_code", return_value="654321"):
            response = client.post(reverse("account_signup"), {"email": new_email, "password1": password, "password2": password})
        self.assertRedirects(response, verification_url, fetch_redirect_response=False)
        self.assertIn("654321", mail.outbox[-1].body)
        client.post(verification_url, {"code": "654321", "action": "verify"})
        new = get_user_model().objects.get(email=new_email)
        self.assertEqual(client.session[SESSION_KEY], str(new.pk))

        # A compatible rollback keeps the expanded schema and its classifications.
        rolled_back = self.migrate(self.expanded)
        profile = rolled_back.get_model("accounts", "UserProfile").objects.get(user_id=new.pk)
        self.assertEqual(profile.private_username, new_email)
        self.assertFalse(profile.legacy_username_login)
        self.restore_migrations()
        for route in (main_url, legacy_url):
            client = Client()
            self.assertEqual(client.post(route, {"login": new.username, "password": password}).status_code, 200)
            self.assertNotIn(SESSION_KEY, client.session)
        client = Client()
        self.assertEqual(client.post(main_url, {"login": new_email, "password": password}).status_code, 302)
        self.assertEqual(client.session[SESSION_KEY], str(new.pk))

    def test_avatar_migration_preserves_existing_profile(self):
        self.addCleanup(self.restore_migrations)
        old_apps = self.migrate(self.after)
        user = old_apps.get_model("auth", "User").objects.create(username="avatar-player")
        old_apps.get_model("accounts", "UserProfile").objects.create(user_id=user.pk, display_name="Rook")

        self.restore_migrations()
        profile = get_user_model().objects.get(pk=user.pk).profile
        self.assertEqual(profile.display_name, "Rook")
        self.assertEqual(profile.avatar_key, "")
