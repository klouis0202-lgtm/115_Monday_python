from celery import shared_task
from django.db import transaction
from django.utils import timezone

from .models import WorkspaceNotification
from .notifications import NOTIFICATION_RETENTION


CLEANUP_BATCH_SIZE = 1000


@shared_task(ignore_result=True)
def delete_expired_workspace_notifications():
    cutoff = timezone.now() - NOTIFICATION_RETENTION
    expired = WorkspaceNotification.objects.filter(created_at__lte=cutoff)
    with transaction.atomic():
        # Hold each candidate until deletion so a chat update cannot refresh it mid-batch.
        candidates = list(
            expired.select_for_update(skip_locked=True).order_by("created_at", "pk")
            .values_list("pk", flat=True)[:CLEANUP_BATCH_SIZE]
        )
        deleted, _ = expired.filter(pk__in=candidates).delete()
    return deleted
