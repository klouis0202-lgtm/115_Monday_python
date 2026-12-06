from unittest.mock import patch

from allauth.account.models import EmailAddress
from django.contrib.auth import SESSION_KEY, get_user_model
from django.core import mail
from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import UserProfile


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    ACCOUNT_RATE_LIMITS=False,
)
class LocalSignupTests(TestCase):
    email = "rook@example.com"
    password = "Qz9!鹹xv2"

    def signup(self, **data):
        return self.client.post(
            reverse("account_signup"),
            {
                "email": self.email,
                "password1": self.password,
                "password2": self.password,
                **data,
            },
        )

    def assert_signup_started(self, response, *, email=None):
        email = email or self.email
        self.assertRedirects(response, reverse("account_email_verification_sent"))
        address = EmailAddress.objects.get(email=email)
        self.assertFalse(address.verified)
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertEqual(mail.outbox[-1].to, [email])
        return address.user

    def test_signup_form_has_optional_private_username(self):
        response = self.client.get(reverse("account_signup"))
        fields = response.context["form"].fields
        self.assertTrue(all(fields[name].required for name in ("email", "password1", "password2")))
        self.assertFalse(fields["private_username"].required)
        self.assertNotIn("display_name", fields)

    def test_omitted_username_uses_normalized_full_email(self):
        user = self.assert_signup_started(self.signup(email="Rook@Example.COM"))
        self.assertEqual(user.profile.private_username, self.email)
        self.assertEqual(user.profile.display_name, f"玩家 {user.pk}")
        self.assertNotEqual(user.username, self.email)
        self.assertFalse(user.profile.legacy_username_login)

    def test_supplied_username_remains_private(self):
        user = self.assert_signup_started(self.signup(private_username="quietrook"))
        self.assertEqual(user.profile.private_username, "quietrook")
        self.assertEqual(user.profile.display_name, f"玩家 {user.pk}")
        self.assertNotEqual(user.username, "quietrook")

    def test_default_can_store_a_254_character_address(self):
        email = f"{'a' * 64}@{'b' * 63}.{'c' * 63}.{'d' * 58}.de"
        self.assertEqual(len(email), 254)
        user = self.assert_signup_started(self.signup(email=email), email=email)
        self.assertEqual(user.profile.private_username, email)

    def test_required_fields_and_matching_passwords(self):
        invalid = (
            ({"email": ""}, "email"),
            ({"password1": ""}, "password1"),
            ({"password2": ""}, "password2"),
            ({"password2": "M7Tg!x19"}, "password2"),
        )
        for data, field in invalid:
            with self.subTest(field=field, data=data):
                response = self.signup(**data)
                self.assertIn(field, response.context["form"].errors)
        self.assertFalse(get_user_model().objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_invalid_passwords_do_not_create_accounts_or_send_codes(self):
        for password in ("Qz9!xv2", "Qz9!xv2tJhLx9A2!K", "hQZ!xmvo", "129!7773", "password1"):
            with self.subTest(password=password):
                response = self.signup(password1=password, password2=password)
                self.assertIn("password1", response.context["form"].errors)
        self.assertFalse(get_user_model().objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_signup_accepts_both_inclusive_password_length_bounds(self):
        for index, password in enumerate((self.password, "Qz9!xv2tJhLx9A2!")):
            with self.subTest(password=password):
                self.client.cookies.clear()
                email = f"player{index}@example.com"
                response = self.signup(email=email, password1=password, password2=password)
                user = self.assert_signup_started(response, email=email)
                self.assertTrue(user.check_password(password))

    def test_profile_write_failure_rolls_back_and_can_be_retried(self):
        with patch.object(UserProfile.objects, "create", side_effect=IntegrityError):
            with self.assertRaises(IntegrityError):
                self.signup()
        self.assertFalse(get_user_model().objects.exists())
        self.assertFalse(EmailAddress.objects.exists())
        self.assertEqual(len(mail.outbox), 0)
        user = self.assert_signup_started(self.signup())
        self.assertEqual(user.profile.private_username, self.email)
