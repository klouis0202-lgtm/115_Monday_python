import logging
from datetime import timedelta

from django.db import DatabaseError
from django.db.models import F, Q
from django.http import JsonResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .models import WorkspaceNotification


logger = logging.getLogger(__name__)
PANEL_SIZE = 25
NOTIFICATION_RETENTION = timedelta(days=5)


def visible_notifications(user, *, at=None):
    from apps.chess.group_membership import groups_for_player

    at = timezone.now() if at is None else at
    return WorkspaceNotification.objects.filter(
        recipient=user, created_at__gt=at - NOTIFICATION_RETENTION,
    ).filter(
        ~Q(kind=WorkspaceNotification.Kind.GROUP_CHAT) | Q(chat_group__in=groups_for_player(user)),
    )


def notify_group_chat(group, message):
    from apps.chess.models import GroupApplication

    recipients = set(group.applications.filter(status=GroupApplication.Status.APPROVED).values_list(
        "applicant_id", flat=True,
    ))
    recipients.add(group.owner_id)
    recipients.discard(message.author_id)
    for recipient in sorted(recipients):
        WorkspaceNotification.objects.update_or_create(
            recipient_id=recipient, chat_group=group, read_at__isnull=True,
            defaults={
                "kind": WorkspaceNotification.Kind.GROUP_CHAT,
                "summary": f"「{group.name}」有新的聊天訊息。",
                "chat_version": message.pk,
                "created_at": message.created_at,
            },
        )


def notification_item(notification):
    url = None
    if notification.application_id and notification.kind != WorkspaceNotification.Kind.APPLICATION_REJECTED:
        url = reverse("chess:group-detail", args=[notification.application.group_id])
        if notification.kind == WorkspaceNotification.Kind.GROUP_APPLICATION:
            url += "#group-applications"
    item = {
        "id": str(notification.pk),
        "summary": notification.summary,
        "url": url,
        "unread": notification.read_at is None,
        "date": timezone.localtime(notification.created_at).strftime("%Y/%m/%d %H:%M"),
    }
    if notification.kind == WorkspaceNotification.Kind.GROUP_CHAT:
        item["url"] = reverse("chess:group-detail", args=[notification.chat_group_id]) + "#group-chat"
        item["version"] = str(notification.chat_version)
    return item


def valid_id(value):
    return value.isascii() and value.isdecimal() and len(value) <= 19 and 0 < int(value) <= 2**63 - 1


@never_cache
@require_http_methods(["GET", "POST"])
def workspace_notifications(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "authentication_required"}, status=401)
    try:
        now = timezone.now()
        owned = visible_notifications(request.user, at=now)
        unread = owned.filter(read_at__isnull=True)
        if request.method == "POST":
            ids = request.POST.getlist("ids")
            versions = request.POST.getlist("versions")
            if len(ids) + len(versions) != 1:
                return JsonResponse({"error": "invalid_notification_ids"}, status=400)
            if versions:
                notification_id, _, version = versions[0].partition(":")
                if not (valid_id(notification_id) and valid_id(version)):
                    return JsonResponse({"error": "invalid_notification_ids"}, status=400)
                selected = owned.filter(pk=notification_id, chat_version=version)
            else:
                if not valid_id(ids[0]):
                    return JsonResponse({"error": "invalid_notification_ids"}, status=400)
                selected = owned.filter(pk=ids[0], chat_version__isnull=True)
            marked = selected.filter(read_at__isnull=True).update(read_at=now)
            return JsonResponse({
                "unread": unread.exists(),
                "marked_read": bool(marked) or selected.filter(read_at__isnull=False).exists(),
            })

        if request.GET.get("status") == "1":
            return JsonResponse({"unread": unread.exists()})
        notifications = owned.select_related("application").order_by(
            F("read_at").desc(nulls_first=True), "-created_at", "-pk",
        )[:PANEL_SIZE]
        return JsonResponse({"items": [notification_item(item) for item in notifications], "unread": unread.exists()})
    except DatabaseError:
        logger.exception("Could not load or update workspace notifications")
        return JsonResponse({"error": "notifications_unavailable"}, status=503)
