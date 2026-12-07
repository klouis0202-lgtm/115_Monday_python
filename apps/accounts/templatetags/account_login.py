from allauth.socialaccount.adapter import get_adapter
from allauth.socialaccount.models import SocialApp
from django import template
from django.core.exceptions import MultipleObjectsReturned


register = template.Library()


@register.simple_tag(takes_context=True)
def google_login_provider(context):
    request = context["request"]
    try:
        provider = get_adapter(request).get_provider(request, "google")
    except (SocialApp.DoesNotExist, MultipleObjectsReturned):
        return None

    app = provider.app
    if app.settings.get("hidden") or not app.client_id.strip() or not app.secret.strip():
        return None
    return provider
