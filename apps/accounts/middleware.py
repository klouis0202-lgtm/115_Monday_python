from allauth.account import app_settings as account_settings
from allauth.account.internal.flows.email_verification_by_code import (
    EMAIL_VERIFICATION_CODE_SESSION_KEY,
    EmailVerificationProcess,
)
from django.contrib import messages
from django.shortcuts import render
from django.utils.cache import add_never_cache_headers
from django.utils.deprecation import MiddlewareMixin

from .email_backend import ResendDeliveryError


class EmailVerificationMiddleware(MiddlewareMixin):
    verification_views = {
        "account_signup",
        "account_login",
        "accounts:legacy_login",
        "account_email_verification_sent",
    }

    def process_view(self, request, view_func, view_args, view_kwargs):
        if (
            request.resolver_match.view_name != "account_email_verification_sent"
            or not account_settings.EMAIL_VERIFICATION_BY_CODE_ENABLED
            or request.user.is_authenticated
        ):
            return None

        # Inspect the pending code before allauth clears it and redirects.
        state = request.session.get(EMAIL_VERIFICATION_CODE_SESSION_KEY)
        if state and not EmailVerificationProcess(request, state).is_valid():
            messages.error(request, "驗證碼已過期，請重新登入以取得新驗證碼")
        return None

    def process_exception(self, request, exception):
        if not isinstance(exception, ResendDeliveryError) or request.method != "POST":
            return None

        view_name = request.resolver_match.view_name
        if view_name not in self.verification_views:
            return None

        response = render(
            request,
            "account/verification_email_unavailable.html",
            {"can_return_to_code": view_name == "account_email_verification_sent"},
            status=503,
        )
        add_never_cache_headers(response)
        return response
