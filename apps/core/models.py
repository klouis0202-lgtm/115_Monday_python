from django.conf import settings
from django.db import models


class WorkspaceNotification(models.Model):
    class Kind(models.TextChoices):
        GROUP_APPLICATION = "group_application", "群組加入申請"
        APPLICATION_APPROVED = "application_approved", "群組申請已批准"
        APPLICATION_REJECTED = "application_rejected", "群組申請已拒絕"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workspace_notifications",
    )
    application = models.ForeignKey("chess.GroupApplication", null=True, on_delete=models.SET_NULL)
    kind = models.CharField(max_length=24, choices=Kind)
    summary = models.CharField(max_length=250)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=("recipient", "read_at"))]
        constraints = [
            models.UniqueConstraint(fields=("application", "kind"), name="core_unique_application_notification"),
        ]
