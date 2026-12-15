from allauth.account import views
from allauth.account.adapter import DefaultAccountAdapter
from allauth.account.models import EmailAddress, EmailConfirmation
from allauth.core import context
from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sites.models import Site
from django.core import mail
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import re_path, reverse


# The default URL configuration registers the code flow instead of this link route.
urlpatterns = [
    re_path(r"^accounts/confirm-email/(?P<key>[-:\w]+)/$", views.confirm_email, name="account_confirm_email"),
]


class VerificationEmailTemplateTests(TestCase):
    user = get_user_model()(username="player")
    local_site_address = "127.0.0.1:8000"

    def setUp(self):
        self.addCleanup(Site.objects.clear_cache)
        Site.objects.update_or_create(
            pk=settings.SITE_ID,
            defaults={"name": self.local_site_address, "domain": self.local_site_address},
        )

    # spectra-scenario: account-email-verification / Verification message renders both formats
    def test_signup_and_follow_up_email_render_the_same_code_in_both_formats(self):
        for name, subject in (
            ("email_confirmation_signup", "ChessOracle｜驗證你的註冊信箱"),
            ("email_confirmation", "ChessOracle｜驗證你的信箱"),
        ):
            with self.subTest(template=name):
                message = DefaultAccountAdapter().render_mail(
                    f"account/email/{name}",
                    "player@example.com",
                    {"code": "083294", "user": self.user},
                )

                self.assertEqual(message.subject, subject)
                (html, mimetype), = message.alternatives
                self.assertEqual(mimetype, "text/html")
                for body in (message.body, html):
                    self.assertIn("ChessOracle", body)
                    self.assertIn("083294", body)
                    self.assertIn("10 分鐘", body)
                    self.assertIn("回到原本的頁面", body)
                    self.assertNotIn(self.local_site_address, body)

    # spectra-scenario: account-email-verification / Link verification uses the public HTTPS site
    @override_settings(
        ROOT_URLCONF=__name__,
        ALLOWED_HOSTS=["chess.example.com"],
        ACCOUNT_EMAIL_VERIFICATION_BY_CODE_ENABLED=False,
    )
    def test_link_verification_fallback(self):
        request = RequestFactory().get("/", secure=True, HTTP_HOST="chess.example.com")
        confirmation = EmailConfirmation(
            email_address=EmailAddress(user=self.user, email="player@example.com"),
            key="test-token",
        )
        with context.request_context(request):
            DefaultAccountAdapter().send_confirmation_mail(request, confirmation, signup=False)

        (message,) = mail.outbox
        link = "https://chess.example.com/accounts/confirm-email/test-token/"
        self.assertIn(link, message.body)
        self.assertIn(f'href="{link}"', message.alternatives[0].content)
        for body in (message.body, message.alternatives[0].content):
            self.assertNotIn(self.local_site_address, body)


class VerificationPageTemplateTests(SimpleTestCase):
    # spectra-scenario: account-email-verification / Verification page provides recovery
    def test_labeled_code_errors_and_resend_are_available_in_account_layout(self):
        class VerificationForm(forms.Form):
            code = forms.CharField(label="Code")

        form = VerificationForm({"code": ""})
        form.add_error("code", "測試錯誤")
        request = RequestFactory().get(reverse("account_email_verification_sent"))
        context = {
            "verify_form": form,
            "can_resend": True,
            "email": "player@example.com",
        }

        page = render_to_string("account/confirm_email_verification_code.html", context, request)

        self.assertIn('class="account-shell"', page)
        self.assertIn('name="csrfmiddlewaretoken"', page)
        self.assertIn('<label for="id_code">驗證碼</label>', page)
        self.assertIn("測試錯誤", page)
        self.assertIn('name="action" value="resend"', page)
        self.assertIn("重新寄送驗證碼", page)

        context["can_resend"] = False
        page = render_to_string("account/confirm_email_verification_code.html", context, request)
        self.assertNotIn('value="resend"', page)
