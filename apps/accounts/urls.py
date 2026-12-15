from django.urls import path

from .legacy_login import LegacyLoginView
from .password_recovery import PasswordRecoveryCodeView, PasswordRecoveryCompleteView
from .views import edit_display_name, read_avatar

app_name = 'accounts'

urlpatterns = [
    path("display-name/", edit_display_name, name="display_name"),
    path("avatar/", read_avatar, name="avatar"),
    path("login/legacy/", LegacyLoginView.as_view(), name="legacy_login"),
    path("password/reset/confirm/", PasswordRecoveryCodeView.as_view(), name="password_recovery_code"),
    path("password/reset/complete/", PasswordRecoveryCompleteView.as_view(), name="password_recovery_complete"),
]
