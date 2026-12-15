import logging

from django.db import DatabaseError
from django.db.models import F
from django.http import JsonResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .models import WorkspaceNotification


logger = logging.getLogger(__name__)
PANEL_SIZE = 25


def notification_item(notification):
    url = None
    if notification.application_id and notification.kind != WorkspaceNotification.Kind.APPLICATION_REJECTED:
        url = reverse("chess:group-detail", args=[notification.application.group_id])
        if notification.kind == WorkspaceNotification.Kind.GROUP_APPLICATION:
            url += "#group-applications"
    return {
        "id": str(notification.pk),
        "summary": notification.summary,
        "url": url,
        "unread": notification.read_at is None,
        "date": timezone.localtime(notification.created_at).strftime("%Y/%m/%d %H:%M"),
    }


@never_cache
@require_http_methods(["GET", "POST"])
def workspace_notifications(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "authentication_required"}, status=401)
    try:
        owned = WorkspaceNotification.objects.filter(recipient=request.user)
        unread = owned.filter(read_at__isnull=True)
        if request.method == "POST":
            ids = request.POST.getlist("ids")
            if len(ids) > PANEL_SIZE or any(
                not value.isascii() or not value.isdecimal() or len(value) > 19 or int(value) > 2**63 - 1
                for value in ids
            ):
                return JsonResponse({"error": "invalid_notification_ids"}, status=400)
            unread.filter(pk__in=ids).update(read_at=timezone.now())
            return JsonResponse({"unread": unread.exists()})

        notifications = owned.select_related("application").order_by(
            F("read_at").desc(nulls_first=True), "-created_at", "-pk",
        )[:PANEL_SIZE]
        return JsonResponse({"items": [notification_item(item) for item in notifications], "unread": unread.exists()})
    except DatabaseError:
        logger.exception("Could not load or update workspace notifications")
        return JsonResponse({"error": "notifications_unavailable"}, status=503)
