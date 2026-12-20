from html.parser import HTMLParser

from django.contrib.auth import SESSION_KEY, get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from allauth.account.models import EmailAddress

from apps.chess.models import Challenge, Game, Room, RoomGroup


PRIMARY_DESTINATIONS = (
    "chess:room-list", "chess:group-list", "chess:challenge-home", "core:workspace",
)


class HeaderLinks(HTMLParser):
    def __init__(self, response):
        super().__init__()
        self.in_header = False
        self.header_seen = False
        self.in_primary_navigation = False
        self.links = []
        self.primary = []
        self.forms = []
        self.feed(response.content.decode(response.charset))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "header" and not self.header_seen:
            self.in_header = True
            self.header_seen = True
        if tag == "nav" and self.in_header:
            self.in_primary_navigation = attrs.get("aria-label") == "主要功能"
        if tag == "a" and self.in_header:
            href = attrs.get("href")
            self.links.append(href)
            if self.in_primary_navigation:
                self.primary.append((href, attrs.get("aria-current")))
        if tag == "form" and self.in_header:
            self.forms.append((attrs.get("method"), attrs.get("action")))

    def handle_endtag(self, tag):
        if tag == "nav":
            self.in_primary_navigation = False
        if tag == "header":
            self.in_header = False


class SignedInNavigationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.player = get_user_model().objects.create_user(
            username="header-player", email="header-player@example.com", password="header-test-password",
        )
        EmailAddress.objects.create(user=cls.player, email=cls.player.email, verified=True, primary=True)
        cls.room = Room.objects.create(owner=cls.player, name="Header test", code="HEADER")
        cls.game = Game.objects.create(room=cls.room, name="Header game", mode=Game.Mode.BOTH)
        cls.replay = Game.objects.create(
            room=cls.room, name="Header replay", mode=Game.Mode.BOTH, status=Game.Status.LEGACY,
        )
        cls.group = RoomGroup.objects.create(owner=cls.player, name="Header group")
        cls.trial = Challenge.objects.create(
            host=cls.player, room=cls.room, name="Header trial", scoring_version="1",
        )

    def assert_primary_navigation(self, response, current=None):
        self.assertEqual(response.status_code, 200)
        header = HeaderLinks(response)
        self.assertEqual(header.primary, [
            (reverse(name), "page" if name == current else None)
            for name in PRIMARY_DESTINATIONS
        ])
        return header

    # spectra-scenario: shared-core-navigation / Player-facing pages expose the same primary destinations
    # spectra-scenario: shared-core-navigation / Workspace navigation identifies the current section
    def test_workspace_pages_expose_the_same_destinations_and_current_section(self):
        self.client.force_login(self.player)
        for route, args, current in (
            ("core:workspace", [], "core:workspace"),
            ("chess:room-list", [], "chess:room-list"),
            ("chess:room-detail", [self.room.pk], "chess:room-list"),
            ("chess:room-trials", [self.room.pk], "chess:room-list"),
            ("chess:group-list", [], "chess:group-list"),
        ):
            with self.subTest(route=route):
                self.assert_primary_navigation(self.client.get(reverse(route, args=args)), current)

    # spectra-scenario: shared-core-navigation / Signed-in player navigates or signs out from any shared page
    def test_signed_in_pages_expose_the_same_workspace_and_logout_actions(self):
        self.client.force_login(self.player)
        pages = (
            ("core:home", [], None),
            ("core:workspace", [], "core:workspace"),
            ("account_logout", [], None),
            ("account_change_password", [], None),
            ("chess:game-detail", [self.game.pk], "chess:room-list"),
        )
        for route, args, current in pages:
            with self.subTest(route=route):
                response = self.client.get(reverse(route, args=args))
                header = self.assert_primary_navigation(response, current)
                for destination in PRIMARY_DESTINATIONS:
                    self.assertEqual(header.links.count(reverse(destination)), 1)
                self.assertIn(("post", reverse("account_logout")), header.forms)

        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.player)
        logout = reverse("account_logout")
        protected.get(logout)
        self.assertIn(SESSION_KEY, protected.session)
        self.assertEqual(protected.post(logout).status_code, 403)
        token = protected.cookies["csrftoken"].value
        self.assertEqual(protected.post(logout, {"csrfmiddlewaretoken": token}).status_code, 302)
        self.assertNotIn(SESSION_KEY, protected.session)

    # spectra-scenario: shared-core-navigation / Player-facing pages expose the same primary destinations
    # spectra-scenario: shared-core-navigation / Anonymous player visits the public home
    # spectra-scenario: shared-core-navigation / Account navigation reflects authentication
    # spectra-scenario: shared-core-navigation / Page-specific destinations remain available
    def test_public_pages_show_primary_navigation_without_logout(self):
        for route, retained_links in (
            ("core:home", ("#features", "#start")),
            ("core:chess-rules", (reverse("core:home"),)),
            ("core:greeting", (reverse("core:home"),)),
            ("account_login", (reverse("core:home"),)),
            ("account_signup", (reverse("core:home"), reverse("account_login"))),
            ("account_reset_password", (reverse("core:home"), reverse("account_login"))),
        ):
            with self.subTest(route=route):
                response = self.client.get(reverse(route))
                header = self.assert_primary_navigation(response)
                for link in retained_links:
                    self.assertIn(link, header.links)
                self.assertNotContains(response, f'action="{reverse("account_logout")}"')

    # spectra-scenario: shared-core-navigation / Guest signs in to reach a primary destination
    @override_settings(ACCOUNT_RATE_LIMITS=False)
    def test_guest_login_resumes_each_header_destination(self):
        login = reverse("account_login")
        destinations = self.assert_primary_navigation(self.client.get(reverse("core:home"))).primary
        for destination, _ in destinations:
            with self.subTest(destination=destination):
                guest = Client()
                response = guest.get(destination)
                self.assertRedirects(response, f"{login}?next={destination}")
                response = guest.post(login, {
                    "login": self.player.email,
                    "password": "header-test-password",
                    "next": destination,
                })
                self.assertRedirects(response, destination)

    # spectra-scenario: shared-core-navigation / Player-facing pages expose the same primary destinations
    # spectra-scenario: shared-core-navigation / Workspace navigation identifies the current section
    # spectra-scenario: shared-core-navigation / Page-specific destinations remain available
    def test_games_and_trials_share_primary_navigation_and_keep_context_links(self):
        self.client.force_login(self.player)
        room = reverse("chess:room-detail", args=[self.room.pk])
        room_trials = reverse("chess:room-trials", args=[self.room.pk])
        replay_game = reverse("chess:game-detail", args=[self.replay.pk])
        for route, args, current, contextual_link in (
            ("chess:game-detail", [self.game.pk], "chess:room-list", room),
            ("chess:game-replay", [self.replay.pk], "chess:room-list", replay_game),
            ("chess:room-trials", [self.room.pk], "chess:room-list", room),
            ("chess:room-trial-create", [self.room.pk], "chess:room-list", room_trials),
            ("chess:challenge-home", [], "chess:challenge-home", None),
            ("chess:challenge-group", [self.group.pk], "chess:challenge-home", None),
            ("chess:challenge-play", [self.trial.public_id], "chess:challenge-home", room),
        ):
            with self.subTest(route=route):
                response = self.client.get(reverse(route, args=args))
                self.assert_primary_navigation(response, current)
                if contextual_link:
                    self.assertContains(response, f'href="{contextual_link}"')

    # spectra-scenario: shared-core-navigation / Guest signs in to reach a primary destination
    def test_trial_invitation_link_uses_existing_guest_sign_in(self):
        play = reverse("chess:challenge-play", args=[self.trial.public_id])
        response = self.client.get(play, follow=True)
        self.assertEqual(response.redirect_chain, [(f'{reverse("account_login")}?next={play}', 302)])
        self.assert_primary_navigation(response)
