import logging
import re

from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Error
from requests import RequestException


logger = logging.getLogger(__name__)
GOOGLE_ERROR_CODES = frozenset({
    "access_denied", "admin_policy_enforced", "invalid_client", "invalid_grant",
    "invalid_request", "invalid_scope", "org_internal", "redirect_uri_mismatch",
    "server_error", "temporarily_unavailable", "unauthorized_client",
})


class SocialAccountAdapter(DefaultSocialAccountAdapter):
    def on_authentication_error(self, request, provider, error=None, exception=None, extra_context=None):
        if provider.id == "google":
            reason = self.google_error_reason(request, exception, extra_context or {})
            logger.warning("Google sign-in failed: %s", reason)
        super().on_authentication_error(request, provider, error, exception, extra_context)

    @staticmethod
    def google_error_reason(request, exception, extra_context):
        if "state_id" in extra_context:
            return "missing_or_expired_session_state"
        if isinstance(exception, OAuth2Error):
            detail = str(exception)
            if detail.startswith("Error retrieving access token:"):
                match = re.search(r'"error"\s*:\s*"([a-z_]+)"', detail)
                if match and match[1] in GOOGLE_ERROR_CODES:
                    return f"token_exchange_{match[1]}"
                return "token_exchange_failed"
            if detail == "Request to user info failed":
                return "userinfo_request_failed"
            return "invalid_provider_response"
        if isinstance(exception, RequestException):
            return "provider_connection_failed"
        if exception is not None:
            return "provider_authentication_failed"
        code = request.GET.get("error", "")
        if code in GOOGLE_ERROR_CODES:
            return f"authorization_{code}"
        return "authorization_failed_or_missing_code"
