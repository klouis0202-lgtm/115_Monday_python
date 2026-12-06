import re

from allauth.account import app_settings
from allauth.account.fields import EmailField
from allauth.account.forms import SignupForm
from django import forms
from django.core.validators import MaxLengthValidator
from django.db import transaction

from .display_names import neutral_display_name, validate_public_display_name
from .models import UserProfile


class LocalSignupForm(SignupForm):
    email = EmailField(max_length=app_settings.EMAIL_MAX_LENGTH)
    private_username = forms.CharField(
        max_length=254,
        required=False,
        label="使用者名稱（選填）",
        help_text="留空時使用電子信箱。此名稱僅供帳號保留，不會公開顯示。",
    )
    display_name = forms.CharField(
        max_length=UserProfile._meta.get_field("display_name").max_length,
        required=False,
        label="顯示名稱（選填）",
        help_text="公開顯示於房間，留空時使用系統提供的玩家名稱。",
    )
    field_order = ["email", "private_username", "display_name", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if password := self.fields.get("password1"):
            password.help_text = "請使用 8～16 個字元，至少包含一個英文字母與一個數字。"

    def clean_email(self):
        email = super().clean_email()
        MaxLengthValidator(self.fields["email"].max_length)(email)
        return email

    def clean_password1(self):
        password = self.cleaned_data["password1"]
        if not 8 <= len(password) <= 16:
            raise forms.ValidationError("密碼須為 8～16 個字元。", code="password_length")
        if not re.search(r"[A-Za-z]", password) or not re.search(r"[0-9]", password):
            raise forms.ValidationError("密碼須包含英文字母與數字。", code="password_composition")
        return password

    def clean(self):
        cleaned_data = super().clean()
        if display_name := cleaned_data.get("display_name"):
            private_username = cleaned_data.get("private_username") or cleaned_data.get("email", "")
            try:
                validate_public_display_name(display_name, private_username=private_username)
            except forms.ValidationError as error:
                self.add_error("display_name", error)
        return cleaned_data

    @transaction.atomic
    def save(self, request):
        return super().save(request)

    def signup(self, request, user):
        UserProfile.objects.create(
            user=user,
            display_name=self.cleaned_data["display_name"] or neutral_display_name(user),
            private_username=self.cleaned_data["private_username"] or user.email,
        )
