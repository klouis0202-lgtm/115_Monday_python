from django.contrib.auth import SESSION_KEY, get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from allauth.account.models import EmailAddress

from apps.chess.models import Game, Room


class SignedInNavigationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.player = get_user_model().objects.create_user(
            username="header-player", email="header-player@example.com", password="header-test-password",
        )
        EmailAddress.objects.create(user=cls.player, email=cls.player.email, verified=True, primary=True)
        room = Room.objects.create(owner=cls.player, name="Header test", code="HEADER")
        cls.game = Game.objects.create(room=room, name="Header game", mode=Game.Mode.BOTH)

    # spectra-scenario: shared-core-navigation / Signed-in player navigates or signs out from any shared page
    def test_signed_in_pages_expose_the_same_workspace_and_logout_actions(self):
        self.client.force_login(self.player)
        urls = (
            reverse("core:home"), reverse("core:workspace"), reverse("account_logout"),
            reverse("account_change_password"), reverse("chess:game-detail", args=[self.game.pk]),
        )
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, f'href="{reverse("core:workspace")}"')
                self.assertContains(response, f'method="post" action="{reverse("account_logout")}"')
                self.assertContains(response, 'aria-label="登入帳號操作"')

        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.player)
        logout = reverse("account_logout")
        protected.get(logout)
        self.assertIn(SESSION_KEY, protected.session)
        self.assertEqual(protected.post(logout).status_code, 403)
        token = protected.cookies["csrftoken"].value
        self.assertEqual(protected.post(logout, {"csrfmiddlewaretoken": token}).status_code, 302)
        self.assertNotIn(SESSION_KEY, protected.session)

    # spectra-scenario: shared-core-navigation / Anonymous player visits the public home
    def test_public_home_has_no_signed_in_controls_for_guests(self):
        response = self.client.get(reverse("core:home"))
        self.assertNotContains(response, f'href="{reverse("core:workspace")}"')
        self.assertNotContains(response, f'action="{reverse("account_logout")}"')
