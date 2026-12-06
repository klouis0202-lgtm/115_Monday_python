import re
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount, SocialApp
from django.contrib.auth import SESSION_KEY, get_user_model
from django.contrib.sites.models import Site
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import UserProfile


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    ACCOUNT_RATE_LIMITS=False,
)
class EmailVerificationTests(TestCase):
    email = "player@example.com"
    password = "CedarNova52x"

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.code_url = reverse("account_email_verification_sent")
        self.login_url = reverse("account_login")

    def _code_from_last_email(self):
        message = mail.outbox[-1]
        self.assertEqual(message.to, [self.email])
        codes = re.findall(r"(?<![0-9])[0-9]{6}(?![0-9])", message.body)
        self.assertEqual(len(codes), 1)
        return codes[0]

    def _signup(self):
        response = self.client.post(
            reverse("account_signup"),
            {
                "email": self.email,
                "password1": self.password,
                "password2": self.password,
            },
        )
        self.assertRedirects(response, self.code_url, fetch_redirect_response=False)
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertFalse(EmailAddress.objects.get(email=self.email).verified)
        return self._code_from_last_email()

    def _create_local_account(self, *, verified):
        user = get_user_model().objects.create_user(
            username="existing_player", email=self.email, password=self.password
        )
        EmailAddress.objects.create(
            user=user, email=self.email, primary=True, verified=verified
        )
        UserProfile.objects.create(user=user, legacy_username_login=True)
        return user

    def _submit_code(self, code):
        return self.client.post(self.code_url, {"code": code, "action": "verify"})

    def _assert_verified_and_signed_in(self):
        address = EmailAddress.objects.get(email=self.email)
        self.assertTrue(address.verified)
        self.assertEqual(self.client.session[SESSION_KEY], str(address.user_id))

    def test_signup_requires_six_digit_code_before_access(self):
        code = self._signup()
        self.assertEqual(self.client.get(self.code_url).status_code, 200)
        self.assertEqual(self._submit_code(code).status_code, 302)
        self._assert_verified_and_signed_in()

    def test_unverified_account_can_complete_verification_on_next_email_login(self):
        self._create_local_account(verified=False)
        response = self.client.post(
            self.login_url, {"login": self.email, "password": self.password}
        )
        self.assertRedirects(response, self.code_url, fetch_redirect_response=False)
        self.assertNotIn(SESSION_KEY, self.client.session)
        code = self._code_from_last_email()
        self.assertEqual(self._submit_code(code).status_code, 302)
        self._assert_verified_and_signed_in()

    def test_verified_account_can_still_sign_in_without_a_code(self):
        user = self._create_local_account(verified=True)
        response = self.client.post(
            reverse("accounts:legacy_login"), {"login": user.username, "password": self.password}
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.session[SESSION_KEY], str(user.pk))
        self.assertEqual(len(mail.outbox), 0)

    def test_code_is_valid_at_six_hundred_seconds(self):
        with patch("allauth.account.internal.flows.code_verification.time") as clock:
            clock.time.return_value = 10_000
            code = self._signup()
            clock.time.return_value = 10_600
            self.assertEqual(self._submit_code(code).status_code, 302)
        self._assert_verified_and_signed_in()

    def test_code_expires_after_six_hundred_seconds(self):
        with patch("allauth.account.internal.flows.code_verification.time") as clock:
            clock.time.return_value = 10_000
            code = self._signup()
            self.assertEqual(self.client.get(self.code_url).status_code, 200)
            clock.time.return_value = 10_601
            response = self.client.post(
                self.code_url, {"code": code, "action": "verify"}, follow=True
            )
        self.assertRedirects(response, self.login_url)
        self.assertContains(response, "驗證碼已過期，請重新登入以取得新驗證碼")
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertFalse(EmailAddress.objects.get(email=self.email).verified)

    def test_verification_without_pending_code_has_no_expiration_notice(self):
        response = self.client.get(self.code_url, follow=True)
        self.assertRedirects(response, self.login_url)
        self.assertNotContains(response, "驗證碼已過期，請重新登入以取得新驗證碼")

    def test_third_incorrect_code_ends_pending_verification(self):
        code = self._signup()
        wrong_code = "000000" if code != "000000" else "000001"
        for _ in range(2):
            self.assertEqual(self._submit_code(wrong_code).status_code, 200)
            self.assertNotIn(SESSION_KEY, self.client.session)
        response = self._submit_code(wrong_code)
        self.assertRedirects(response, self.login_url, fetch_redirect_response=False)
        response = self._submit_code(code)
        self.assertRedirects(response, self.login_url, fetch_redirect_response=False)
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertFalse(EmailAddress.objects.get(email=self.email).verified)

    def test_resend_issues_fresh_codes_and_stops_after_two_messages(self):
        first_code = self._signup()
        resend_codes = [
            code for code in ("123456", "654321", "111222") if code != first_code
        ][:2]
        with patch(
            "allauth.account.adapter.DefaultAccountAdapter.generate_email_verification_code",
            side_effect=[*resend_codes, "999999"],
        ) as generator:
            for code in resend_codes:
                response = self.client.post(self.code_url, {"action": "resend"})
                self.assertRedirects(response, self.code_url, fetch_redirect_response=False)
                self.assertEqual(self._code_from_last_email(), code)
            self.client.post(self.code_url, {"action": "resend"})
            self.assertEqual(generator.call_count, 2)
        self.assertEqual(len(mail.outbox), 3)
        self.assertEqual(self._submit_code(first_code).status_code, 200)
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertEqual(self._submit_code(resend_codes[-1]).status_code, 302)
        self._assert_verified_and_signed_in()

    @override_settings(ACCOUNT_RATE_LIMITS={"confirm_email": "1/10s/key"})
    def test_resend_rate_limit_preserves_previously_delivered_code(self):
        code = self._signup()
        response = self.client.post(self.code_url, {"action": "resend"})
        self.assertEqual(response.status_code, 429)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(self._submit_code(code).status_code, 302)
        self._assert_verified_and_signed_in()

    def _google_callback(self):
        app = SocialApp.objects.create(
            provider="google", name="Google", client_id="test-client", secret="test-secret"
        )
        app.sites.add(Site.objects.get_current())
        start = self.client.post(reverse("google_login"))
        state = parse_qs(urlsplit(start["Location"]).query)["state"][0]
        adapter = "allauth.socialaccount.providers.google.views.GoogleOAuth2Adapter"
        with (
            patch(
                f"{adapter}.get_access_token_data",
                return_value={"access_token": "test-token"},
            ),
            patch(
                f"{adapter}._fetch_user_info",
                return_value={
                    "id": "google-test-user",
                    "email": self.email,
                    "verified_email": True,
                },
            ),
        ):
            return self.client.get(
                reverse("google_callback"), {"state": state, "code": "test-code"}
            )

    def test_provider_verified_google_callback_does_not_send_a_local_code(self):
        self.assertEqual(self._google_callback().status_code, 302)
        self._assert_verified_and_signed_in()
        self.assertEqual(len(mail.outbox), 0)

    def test_provider_verified_google_callback_links_the_existing_email_account(self):
        existing = self._create_local_account(verified=True)
        self.assertEqual(self._google_callback().status_code, 302)
        self.assertEqual(self.client.session[SESSION_KEY], str(existing.pk))
        self.assertEqual(SocialAccount.objects.get(provider="google").user_id, existing.pk)
        self.assertEqual(get_user_model().objects.count(), 1)
        self.assertEqual(len(mail.outbox), 0)
