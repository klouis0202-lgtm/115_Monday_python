from unittest.mock import Mock, patch

from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib.auth import SESSION_KEY, get_user_model
from django.contrib.sites.models import Site
from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils.translation import gettext
from requests import Timeout

from .email_backend import ResendDeliveryError
from .models import UserProfile


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    ACCOUNT_RATE_LIMITS=False,
)
class PasswordRecoveryTests(TestCase):
    password = "Original-password-72"
    new_password = "A-new-long-recovery-passphrase-82"
    code = "ABCD-EF72"
    email = "rook@example.com"
    neutral_message = "如果這個信箱符合重設條件，你會收到一次性密碼重設碼。"

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.reset_url = reverse("account_reset_password")
        self.confirm_url = reverse("account_confirm_password_reset_code")
        self.complete_url = reverse("account_complete_password_reset")

    def create_account(self, email, *, verified=True, active=True, password=password):
        user = get_user_model().objects.create_user(email.split("@")[0], email=email, password=password, is_active=active)
        EmailAddress.objects.create(user=user, email=email, verified=verified, primary=True)
        return user

    def request_code(self, email, client=None):
        return (client or self.client).post(self.reset_url, {"email": email})

    def assert_generic_code_page(self, response, client=None):
        self.assertRedirects(response, reverse("account_confirm_password_reset_code"), fetch_redirect_response=False)
        page = (client or self.client).get(response.url)
        self.assertContains(page, self.neutral_message)
        self.assertContains(page, 'name="code"')

    def submit_code(self, code, client=None):
        return (client or self.client).post(self.confirm_url, {"code": code})

    def set_password(self, password, client=None, confirmation=None):
        return (client or self.client).post(
            self.complete_url, {"password1": password, "password2": confirmation or password}
        )

    # spectra-scenario: email-first-local-accounts / Requesting a reset with or without an eligible account
    # spectra-scenario: email-first-local-accounts / Reset email presents the ChessOracle brand
    def test_only_eligible_accounts_receive_mail_but_every_address_sees_the_same_page(self):
        local_site_address = "127.0.0.1:8000"
        self.addCleanup(Site.objects.clear_cache)
        Site.objects.update_or_create(
            pk=settings.SITE_ID,
            defaults={"name": local_site_address, "domain": local_site_address},
        )
        self.create_account(self.email)
        self.create_account("unverified@example.com", verified=False)
        self.create_account("inactive@example.com", active=False)
        self.create_account("google@example.com", password=None)
        self.create_account("ambiguous@example.com")
        other = self.create_account("other@example.com")
        EmailAddress.objects.filter(user=other).update(email="AMBIGUOUS@example.com")
        with patch("allauth.account.adapter.DefaultAccountAdapter.generate_password_reset_code", return_value=self.code):
            for email in (
                self.email,
                "unknown@example.com",
                "unverified@example.com",
                "inactive@example.com",
                "google@example.com",
                "ambiguous@example.com",
            ):
                with self.subTest(email=email):
                    client = Client()
                    self.assert_generic_code_page(self.request_code(email, client), client)
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, [self.email])
        self.assertTrue(message.subject.startswith("ChessOracle｜"))
        self.assertEqual(message.subject.count("ChessOracle"), 1)
        self.assertNotIn(local_site_address, message.subject)
        self.assertIn("ChessOracle", message.body)
        self.assertNotIn(local_site_address, message.body)
        self.assertIn(self.code, message.body)
        self.assertIn(
            gettext("Your password reset code is listed below. Please enter it in your open browser window."),
            message.body,
        )

    # spectra-scenario: email-first-local-accounts / Delivery fails
    @override_settings(
        EMAIL_BACKEND="apps.accounts.email_backend.ResendEmailBackend",
        RESEND_API_KEY="mock-token",
        DEFAULT_FROM_EMAIL="ChessOracle <mail@example.com>",
    )
    def test_resend_provider_delivery_and_timeout_do_not_reveal_eligibility(self):
        self.create_account(self.email)
        accepted = Mock(status_code=201)
        accepted.json.return_value = {"id": "reset-request"}
        with (
            patch("allauth.account.adapter.DefaultAccountAdapter.generate_password_reset_code", return_value=self.code),
            patch("apps.accounts.email_backend.requests.post", side_effect=[accepted, Timeout]) as post,
        ):
            self.assert_generic_code_page(self.request_code(self.email))
            self.assertEqual(post.call_args.kwargs["json"]["to"], [self.email])
            self.assertIn(self.code, post.call_args.kwargs["json"]["text"])
            failed_client = Client()
            with self.assertLogs("apps.accounts.email_backend", level="WARNING"):
                self.assert_generic_code_page(self.request_code(self.email, failed_client), failed_client)
            unknown_client = Client()
            self.assert_generic_code_page(self.request_code("unknown@example.com", unknown_client), unknown_client)
        self.assertEqual(post.call_count, 2)

    def test_resend_from_code_page_replaces_previous_code_and_restarts_expiry(self):
        self.create_account(self.email)
        replacement = "JKMN-PQ82"
        with (
            patch("allauth.account.adapter.DefaultAccountAdapter.generate_password_reset_code", side_effect=[self.code, self.code, replacement]),
            patch("allauth.account.internal.flows.code_verification.time") as clock,
        ):
            clock.time.return_value = 10_000
            self.assert_generic_code_page(self.request_code(self.email))
            page = self.client.get(self.confirm_url)
            self.assertContains(page, "重新索取重設碼")
            self.assertContains(page, f'action="{self.reset_url}"')
            self.assertContains(page, f'name="email" value="{self.email}"')
            clock.time.return_value = 10_100
            self.assert_generic_code_page(self.request_code(self.email))
            self.assertIn(replacement, mail.outbox[-1].body)
            self.assertEqual(self.submit_code(self.code).status_code, 200)
            clock.time.return_value = 10_250
            self.assertRedirects(self.submit_code(replacement), reverse("account_complete_password_reset"))
        self.assertEqual(len(mail.outbox), 2)

    def test_code_expiry_and_exhausted_attempts_require_a_new_request(self):
        self.create_account(self.email)
        with (
            patch("allauth.account.adapter.DefaultAccountAdapter.generate_password_reset_code", return_value=self.code),
            patch("allauth.account.internal.flows.code_verification.time") as clock,
        ):
            clock.time.return_value = 10_000
            self.request_code(self.email)
            clock.time.return_value = 10_181
            self.assertRedirects(self.submit_code(self.code), self.reset_url)
            self.request_code(self.email)
            for _ in range(2):
                self.assertEqual(self.submit_code("XXXX-YYYY").status_code, 200)
            self.assertRedirects(self.submit_code("XXXX-YYYY"), self.reset_url)
            self.assertRedirects(self.submit_code(self.code), self.reset_url)

    @override_settings(ACCOUNT_RATE_LIMITS={"reset_password": "1/m/key"})
    def test_rate_limited_resend_leaves_current_code_usable(self):
        self.create_account(self.email)
        with patch("allauth.account.adapter.DefaultAccountAdapter.generate_password_reset_code", return_value=self.code):
            self.request_code(self.email)
            self.assertEqual(self.request_code(self.email).status_code, 429)
        self.assertEqual(len(mail.outbox), 1)
        self.assertRedirects(self.submit_code(self.code), reverse("account_complete_password_reset"))

    # spectra-scenario: email-first-local-accounts / Delivery fails
    def test_delivery_failure_during_resend_leaves_current_code_usable(self):
        self.create_account(self.email)
        with patch("allauth.account.adapter.DefaultAccountAdapter.generate_password_reset_code", return_value=self.code):
            self.request_code(self.email)
        with (
            patch("allauth.account.adapter.DefaultAccountAdapter.generate_password_reset_code", return_value="JKMN-PQ82"),
            patch("allauth.account.adapter.DefaultAccountAdapter.send_mail", side_effect=ResendDeliveryError("mock timeout")),
        ):
            self.assert_generic_code_page(self.request_code(self.email))
        self.assertEqual(len(mail.outbox), 1)
        self.assertRedirects(self.submit_code(self.code), reverse("account_complete_password_reset"))

    def test_verify_code_is_bound_to_the_recovery_session_and_purpose(self):
        self.create_account(self.email)
        signup_code_url = reverse("account_email_verification_sent")
        with (
            patch("allauth.account.adapter.DefaultAccountAdapter.generate_email_verification_code", return_value="654321"),
            patch("allauth.account.adapter.DefaultAccountAdapter.generate_password_reset_code", return_value=self.code),
        ):
            self.client.post(reverse("account_signup"), {"email": "pawn@example.com", "password1": "PineStory83", "password2": "PineStory83"})
            self.request_code(self.email)
        self.assertRedirects(self.submit_code(self.code, Client()), self.reset_url)
        self.assertEqual(self.submit_code("654321").status_code, 200)
        self.assertEqual(self.client.post(signup_code_url, {"action": "verify", "code": self.code}).status_code, 200)
        self.assertRedirects(self.submit_code(self.code), reverse("account_complete_password_reset"))
        self.assertEqual(self.client.post(signup_code_url, {"action": "verify", "code": "654321"}).status_code, 302)

    def test_confirm_then_save_once_and_keep_existing_login_methods(self):
        user = self.create_account(self.email)
        UserProfile.objects.create(user=user, legacy_username_login=True)
        self.assertRedirects(self.set_password(self.new_password), self.reset_url)
        with patch("allauth.account.adapter.DefaultAccountAdapter.generate_password_reset_code", return_value=self.code):
            self.request_code(self.email)
        self.assertRedirects(self.set_password(self.new_password), self.confirm_url)
        self.assertRedirects(self.submit_code(self.code), self.complete_url)
        self.assertEqual(self.set_password("password").status_code, 200)
        self.assertEqual(self.set_password(self.new_password, confirmation="Different-92").status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.check_password(self.password))
        self.assertRedirects(self.set_password(self.new_password), reverse("account_password_reset_completed"))
        self.assertRedirects(self.set_password(self.password), self.reset_url)
        user.refresh_from_db()
        self.assertTrue(user.check_password(self.new_password))
        self.assertFalse(user.check_password(self.password))
        self.assertTrue(EmailAddress.objects.get(user=user).verified)
        for route, identifier in (("account_login", self.email), ("accounts:legacy_login", user.username)):
            with self.subTest(route=route):
                client = Client()
                self.assertEqual(client.post(reverse(route), {"login": identifier, "password": self.password}).status_code, 200)
                self.assertEqual(client.post(reverse(route), {"login": identifier, "password": self.new_password}).status_code, 302)
                self.assertEqual(client.session[SESSION_KEY], str(user.pk))

    def test_confirmation_starts_its_own_expiry_window(self):
        user = self.create_account(self.email)
        with (
            patch("allauth.account.adapter.DefaultAccountAdapter.generate_password_reset_code", return_value=self.code),
            patch("allauth.account.internal.flows.code_verification.time") as clock,
            patch("apps.accounts.password_recovery.time", clock),
        ):
            clock.time.return_value = 10_000
            self.request_code(self.email)
            clock.time.return_value = 10_150
            self.assertRedirects(self.submit_code(self.code), self.complete_url)
            clock.time.return_value = 10_320
            self.assertEqual(self.client.get(self.complete_url).status_code, 200)
            clock.time.return_value = 10_331
            self.assertRedirects(self.set_password(self.new_password), self.reset_url)
        user.refresh_from_db()
        self.assertTrue(user.check_password(self.password))

    def test_recovery_cannot_verify_a_revoked_registration_address(self):
        user = self.create_account(self.email)
        with patch("allauth.account.adapter.DefaultAccountAdapter.generate_password_reset_code", return_value=self.code):
            self.request_code(self.email)
        EmailAddress.objects.filter(user=user).update(verified=False)
        self.assertRedirects(self.submit_code(self.code), self.reset_url)
        self.assertFalse(EmailAddress.objects.get(user=user).verified)
        self.assertRedirects(self.set_password(self.new_password), self.reset_url)

    def test_one_successful_reset_invalidates_other_confirmed_grants(self):
        user = self.create_account(self.email)
        other = Client()
        with patch("allauth.account.adapter.DefaultAccountAdapter.generate_password_reset_code", return_value=self.code):
            for client in (self.client, other):
                self.request_code(self.email, client)
                self.assertRedirects(self.submit_code(self.code, client), self.complete_url)
        self.assertRedirects(self.set_password(self.new_password), reverse("account_password_reset_completed"))
        self.assertRedirects(self.set_password("Unrelated-password-93", other), self.reset_url)
        user.refresh_from_db()
        self.assertTrue(user.check_password(self.new_password))
