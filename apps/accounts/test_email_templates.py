from django import forms
from django.contrib.auth import get_user_model
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.urls import reverse

from allauth.account.adapter import DefaultAccountAdapter


@override_settings(ACCOUNT_EMAIL_SUBJECT_PREFIX="")
class VerificationEmailTemplateTests(SimpleTestCase):
    user = get_user_model()(username="player")

    def test_signup_and_follow_up_email_render_the_same_code_in_both_formats(self):
        for name in ("email_confirmation_signup", "email_confirmation"):
            with self.subTest(template=name):
                message = DefaultAccountAdapter().render_mail(
                    f"account/email/{name}",
                    "player@example.com",
                    {"code": "083294", "user": self.user},
                )

                self.assertIn("ChessOracle", message.subject)
                self.assertIn("驗證", message.subject)
                (html, mimetype), = message.alternatives
                self.assertEqual(mimetype, "text/html")
                for body in (message.body, html):
                    self.assertIn("ChessOracle", body)
                    self.assertIn("083294", body)
                    self.assertIn("10 分鐘", body)
                    self.assertIn("回到原本的頁面", body)

    def test_link_verification_fallback(self):
        link = "https://example.com/accounts/confirm-email/test-token/"
        message = DefaultAccountAdapter().render_mail(
            "account/email/email_confirmation",
            "player@example.com",
            {"activate_url": link, "user": self.user},
        )

        self.assertIn(link, message.body)
        self.assertIn(f'href="{link}"', message.alternatives[0].content)


class VerificationPageTemplateTests(SimpleTestCase):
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
