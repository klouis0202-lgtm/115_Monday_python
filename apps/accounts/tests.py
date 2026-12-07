from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from allauth.socialaccount.models import SocialApp
from allauth.socialaccount.providers.oauth2.client import OAuth2Error
from django.contrib.sites.models import Site
from django.test import TestCase
from django.urls import reverse


class GoogleLoginTests(TestCase):
    def test_login_page_without_google_configuration(self):
        response = self.client.get(reverse("account_login"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "使用 Google 登入")
        self.assertContains(response, "登入帳號")

    def test_login_page_with_incomplete_google_credentials(self):
        app = SocialApp.objects.create(provider="google", name="Google", client_id="test-client", secret=" ")
        app.sites.add(Site.objects.get_current())

        response = self.client.get(reverse("account_login"))

        self.assertNotContains(response, "使用 Google 登入")
        self.assertContains(response, "登入帳號")

    def test_login_page_with_conflicting_google_apps(self):
        site = Site.objects.get_current()
        for client_id in ("test-first", "test-second"):
            app = SocialApp.objects.create(provider="google", name="Google", client_id=client_id, secret="test-secret")
            app.sites.add(site)

        response = self.client.get(reverse("account_login"))

        self.assertNotContains(response, "使用 Google 登入")
        self.assertContains(response, "登入帳號")

    def test_google_button_starts_oauth_and_preserves_next(self):
        app = SocialApp.objects.create(provider="google", name="Google", client_id="test-client", secret="test-secret")
        app.sites.add(Site.objects.get_current())
        destination = "/chess/rooms/?tab=one&sort=two"
        response = self.client.get(reverse("account_login"), {"next": destination})
        self.assertContains(response, "使用 Google 登入")
        self.assertContains(response, 'method="post" action="' + reverse("google_login"))
        response = self.client.post(reverse("google_login") + "?next=%2Fchess%2Frooms%2F%3Ftab%3Done%26sort%3Dtwo")
        self.assertEqual(response.status_code, 302)
        target = urlsplit(response["Location"])
        self.assertEqual(target.netloc, "accounts.google.com")
        query = parse_qs(target.query)
        self.assertEqual(query["client_id"], ["test-client"])
        self.assertEqual(query["redirect_uri"], ["http://testserver" + reverse("google_callback")])
        self.assertTrue(query.get("state"))
        states = self.client.session["socialaccount_states"]
        self.assertEqual(states[query["state"][0]][0]["next"], destination)

    def test_failed_callback_without_state_links_back_to_login_and_logs_safe_reason(self):
        app = SocialApp.objects.create(provider="google", name="Google", client_id="test-client", secret="test-secret")
        app.sites.add(Site.objects.get_current())
        with self.assertLogs("apps.accounts.social_adapter", level="WARNING") as logs:
            response = self.client.get(reverse("google_callback"), {"state": "abandoned-oauth-state"})
        self.assertContains(response, "返回登入頁", status_code=401)
        self.assertIn("missing_or_expired_session_state", logs.output[0])
        self.assertNotIn("abandoned-oauth-state", logs.output[0])

    def test_token_exchange_logs_known_error_without_provider_payload(self):
        app = SocialApp.objects.create(provider="google", name="Google", client_id="test-client", secret="test-secret")
        app.sites.add(Site.objects.get_current())
        started = self.client.post(reverse("google_login"))
        state = parse_qs(urlsplit(started["Location"]).query)["state"][0]
        error = OAuth2Error('Error retrieving access token: b\'{"error":"invalid_grant","error_description":"untrusted detail"}\'')
        with (
            patch("allauth.socialaccount.providers.google.views.GoogleOAuth2Adapter.get_access_token_data", side_effect=error),
            self.assertLogs("apps.accounts.social_adapter", level="WARNING") as logs,
        ):
            response = self.client.get(reverse("google_callback"), {"state": state, "code": "fake-code"})
        self.assertContains(response, "返回登入頁", status_code=401)
        self.assertIn("token_exchange_invalid_grant", logs.output[0])
        for sensitive in (state, "untrusted detail", "fake-code"):
            self.assertNotIn(sensitive, logs.output[0])
            self.assertNotContains(response, sensitive, status_code=401)
