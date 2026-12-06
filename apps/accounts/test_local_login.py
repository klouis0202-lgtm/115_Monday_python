from allauth.account.models import EmailAddress
from django.contrib.auth import SESSION_KEY, get_user_model
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import UserProfile


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    ACCOUNT_RATE_LIMITS=False,
)
class LocalLoginTests(TestCase):
    password = "This-existing-password-is-longer-than-16"

    def make_user(self, username, email, *, legacy=False, verified=True):
        user = get_user_model().objects.create_user(username, email=email, password=self.password)
        EmailAddress.objects.create(user=user, email=email, verified=verified, primary=True)
        UserProfile.objects.create(user=user, private_username="quietrook", legacy_username_login=legacy)
        return user

    def login(self, route, identifier, password=None, client=None):
        return (client or self.client).post(
            reverse(route), {"login": identifier, "password": password or self.password}
        )

    def test_new_account_can_sign_in_only_by_email(self):
        user = self.make_user("generated-rook", "rook@example.com")
        for route in ("account_login", "accounts:legacy_login"):
            for identifier in (user.username, "quietrook"):
                with self.subTest(route=route, identifier=identifier):
                    self.assertEqual(self.login(route, identifier).status_code, 200)
                    self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertEqual(self.login("accounts:legacy_login", user.email).status_code, 200)
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(self.login("account_login", user.email).status_code, 302)
        self.assertEqual(self.client.session[SESSION_KEY], str(user.pk))

    def test_username_and_email_can_identify_different_accounts(self):
        legacy = self.make_user("rook@example.com", "legacy@example.com", legacy=True)
        new = self.make_user("another-rook", "rook@example.com")
        original_password_hash = legacy.password
        for route, expected in (("accounts:legacy_login", legacy), ("account_login", new)):
            with self.subTest(route=route):
                client = Client()
                self.assertEqual(self.login(route, "rook@example.com", client=client).status_code, 302)
                self.assertEqual(client.session[SESSION_KEY], str(expected.pk))
        legacy.refresh_from_db()
        self.assertEqual(legacy.password, original_password_hash)

    def test_legacy_entry_cannot_start_verification_for_new_accounts(self):
        new = self.make_user("new-rook", "new@example.com", verified=False)
        self.assertEqual(self.login("accounts:legacy_login", new.username).status_code, 200)
        self.assertEqual(len(mail.outbox), 0)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_legacy_entry_preserves_mandatory_email_verification(self):
        old = self.make_user("old-rook", "old@example.com", legacy=True, verified=False)
        response = self.login("accounts:legacy_login", old.username)
        self.assertRedirects(response, reverse("account_email_verification_sent"), fetch_redirect_response=False)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [old.email])
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_login_pages_offer_separate_identifier_fields(self):
        legacy_url = reverse("accounts:legacy_login")
        main = self.client.get(reverse("account_login"))
        self.assertContains(main, 'type="email" name="login"')
        self.assertContains(main, legacy_url)
        legacy = self.client.get(legacy_url)
        self.assertContains(legacy, 'type="text" name="login"')
        self.assertNotContains(legacy, 'type="email" name="login"')
