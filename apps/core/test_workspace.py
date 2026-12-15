from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class WorkspaceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.credentials = {"login": "workspace@example.com", "password": "a-long-test-password"}
        user = get_user_model().objects.create_user(
            username="workspace-player",
            email=cls.credentials["login"],
            password=cls.credentials["password"],
        )
        EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)

    # spectra-scenario: workspace-home / Sign-in opens the workspace
    def test_sign_in_opens_workspace_with_navigation(self):
        response = self.client.post(reverse("account_login"), self.credentials, follow=True)
        self.assertEqual(response.redirect_chain, [("/workspace/", 302)])
        for route in ("accounts:display_name", "chess:room-list", "chess:group-list"):
            self.assertContains(response, f'href="{reverse(route)}"')

    # spectra-scenario: workspace-home / Sign-in retains the requested destination
    def test_sign_in_retains_requested_destination(self):
        destination = reverse("chess:group-list")
        response = self.client.post(reverse("account_login"), {**self.credentials, "next": destination})
        self.assertRedirects(response, destination)

    # spectra-scenario: workspace-home / Guest requests the workspace
    def test_guest_redirects_to_sign_in(self):
        self.assertRedirects(
            self.client.get("/workspace/"),
            reverse("account_login") + "?next=/workspace/",
        )
