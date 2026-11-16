from urllib.parse import parse_qs, urlsplit

from allauth.socialaccount.models import SocialApp
from django.contrib.sites.models import Site
from django.test import TestCase
from django.urls import reverse


class GoogleLoginTests(TestCase):
    def test_login_page_without_google_configuration(self):
        response = self.client.get(reverse("account_login"))
        self.assertEqual(response.status_code, 200)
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
