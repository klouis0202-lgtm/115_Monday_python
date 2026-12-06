from django.urls import path

from .legacy_login import LegacyLoginView
from .password_recovery import PasswordRecoveryCodeView, PasswordRecoveryCompleteView

app_name = 'accounts'

urlpatterns = [
    path("login/legacy/", LegacyLoginView.as_view(), name="legacy_login"),
    path("password/reset/confirm/", PasswordRecoveryCodeView.as_view(), name="password_recovery_code"),
    path("password/reset/complete/", PasswordRecoveryCompleteView.as_view(), name="password_recovery_complete"),
]
