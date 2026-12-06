from allauth.account.auth_backends import AuthenticationBackend
from allauth.account.forms import LoginForm
from allauth.account.internal.userkit import get_user_by_username
from allauth.account.views import LoginView
from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.urls import reverse


class LegacyLoginBackend(AuthenticationBackend):
    def authenticate(self, request, **credentials):
        if not credentials.get("legacy_username_only"):
            return None
        user = super().authenticate(request, **credentials)
        if user is None:
            # Stop Django's normal username backend from admitting an ineligible account.
            raise PermissionDenied
        return user

    def _authenticate(self, request, **credentials):
        username = credentials["username"]
        users = get_user_model()._default_manager
        try:
            user = users.get_by_natural_key(username)
        except users.model.DoesNotExist:
            user = get_user_by_username(username)
        profile = getattr(user, "profile", None)
        if profile and profile.legacy_username_login:
            return self._check_password(user, credentials["password"])
        return None


class LegacyLoginForm(LoginForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        username_field = get_user_model()._meta.get_field("username")
        self.fields["login"] = forms.CharField(
            label="使用者名稱",
            max_length=username_field.max_length,
            widget=forms.TextInput(attrs={"autocomplete": "username"}),
        )

    def user_credentials(self):
        return {
            "username": self.cleaned_data["login"],
            "password": self.cleaned_data["password"],
            "legacy_username_only": True,
        }

    def _clean_with_password(self, credentials):
        try:
            return super()._clean_with_password(credentials)
        except forms.ValidationError as error:
            if error.code != "email_password_mismatch":
                raise
            raise forms.ValidationError("使用者名稱或密碼不正確。", code="username_password_mismatch") from error


class LegacyLoginView(LoginView):
    form_class = LegacyLoginForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["legacy_login_action"] = reverse("accounts:legacy_login")
        return context
