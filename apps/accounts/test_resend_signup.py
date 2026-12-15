import re
from unittest.mock import Mock, patch

from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib.auth import SESSION_KEY, get_user_model
from django.contrib.sites.models import Site
from django.core.mail import get_connection
from django.test import TestCase, override_settings
from django.urls import reverse
from requests import Timeout

from apps.accounts.email_backend import ResendEmailBackend
from config.settings import base


@override_settings(
    EMAIL_BACKEND="apps.accounts.email_backend.ResendEmailBackend",
    RESEND_API_KEY="token-for-mock-only",
    DEFAULT_FROM_EMAIL="ChessOracle <mail@example.com>",
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    ACCOUNT_RATE_LIMITS=False,
)
class ResendSignupTests(TestCase):
    email = "signup@example.com"
    password = "SunsetForge52"

    def signup(self):
        return self.client.post(
            reverse("account_signup"),
            {
                "email": self.email,
                "password1": self.password,
                "password2": self.password,
            },
        )

    def login(self):
        return self.client.post(
            reverse("account_login"), {"login": self.email, "password": self.password}
        )

    def assert_waiting_for_verification(self):
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertFalse(EmailAddress.objects.get(email=self.email).verified)

    # spectra-scenario: account-email-verification / Verification message renders both formats
    def test_signup_uses_configured_resend_backend_through_verification(self):
        local_site_address = "127.0.0.1:8000"
        self.addCleanup(Site.objects.clear_cache)
        Site.objects.update_or_create(
            pk=settings.SITE_ID,
            defaults={"name": local_site_address, "domain": local_site_address},
        )
        response = Mock(status_code=201)
        response.json.return_value = {"id": "test-resend-id"}
        with patch("apps.accounts.email_backend.requests.post", return_value=response) as post:
            result = self.signup()
        self.assertIs(type(get_connection(base.EMAIL_BACKEND)), ResendEmailBackend)
        code_url = reverse("account_email_verification_sent")
        self.assertRedirects(result, code_url)
        self.assert_waiting_for_verification()
        payload = post.call_args.kwargs["json"]
        self.assertEqual(payload["from"], "ChessOracle <mail@example.com>")
        self.assertEqual(payload["to"], [self.email])
        self.assertEqual(payload["subject"], "ChessOracle｜驗證你的註冊信箱")
        (code,) = re.findall(r"(?<![0-9])[0-9]{6}(?![0-9])", payload["text"])
        self.assertIn(code, payload["html"])
        for body in (payload["text"], payload["html"]):
            self.assertNotIn(local_site_address, body)
        result = self.client.post(code_url, {"action": "verify", "code": code})
        self.assertEqual(result.status_code, 302)
        address = EmailAddress.objects.get(email=self.email)
        self.assertTrue(address.verified)
        self.assertEqual(self.client.session[SESSION_KEY], str(address.user_id))

    def test_failed_signup_suggests_signing_in_to_retry(self):
        with (
            patch("apps.accounts.email_backend.requests.post", side_effect=Timeout),
            self.assertLogs("apps.accounts.email_backend", level="WARNING"),
        ):
            result = self.signup()
        self.assertContains(result, "暫時無法寄出驗證信", status_code=503)
        self.assertContains(result, reverse("account_login"), status_code=503)
        self.assert_waiting_for_verification()
        accepted = Mock(status_code=201)
        accepted.json.return_value = {"id": "retried"}
        with patch("apps.accounts.email_backend.requests.post", return_value=accepted):
            retried = self.login()
        self.assertRedirects(retried, reverse("account_email_verification_sent"))

    def test_failed_existing_account_verification_keeps_account_signed_out(self):
        user = get_user_model().objects.create_user(
            username="existing_player", email=self.email, password=self.password
        )
        EmailAddress.objects.create(user=user, email=self.email, primary=True)
        with (
            patch("apps.accounts.email_backend.requests.post", return_value=Mock(status_code=403)),
            self.assertLogs("apps.accounts.email_backend", level="WARNING"),
        ):
            result = self.login()
        self.assertContains(result, "暫時無法寄出驗證信", status_code=503)
        self.assert_waiting_for_verification()

    def test_failed_resend_keeps_the_previously_delivered_code_usable(self):
        response = Mock(status_code=201)
        response.json.return_value = {"id": "test-resend-id"}
        with patch("apps.accounts.email_backend.requests.post", return_value=response) as post:
            self.signup()
        (code,) = re.findall(r"(?<![0-9])[0-9]{6}(?![0-9])", post.call_args.kwargs["json"]["text"])
        code_url = reverse("account_email_verification_sent")

        with (
            patch("apps.accounts.email_backend.requests.post", side_effect=Timeout),
            self.assertLogs("apps.accounts.email_backend", level="WARNING"),
        ):
            result = self.client.post(code_url, {"action": "resend"})
        self.assertContains(result, "暫時無法寄出驗證信", status_code=503)
        self.assertContains(result, code_url, status_code=503)
        self.assert_waiting_for_verification()
        result = self.client.post(code_url, {"action": "verify", "code": code})
        self.assertEqual(result.status_code, 302)
        self.assertTrue(EmailAddress.objects.get(email=self.email).verified)
