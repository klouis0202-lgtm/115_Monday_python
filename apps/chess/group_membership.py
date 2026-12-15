from enum import StrEnum

from django.core.cache import cache
from django.db import transaction
from django.shortcuts import get_object_or_404

from apps.accounts.display_names import public_display_name
from apps.core.models import WorkspaceNotification

from .models import GroupApplication, RoomGroup


class JoinResult(StrEnum):
    SUBMITTED = "submitted"
    PENDING = "pending"
    MEMBER = "member"
    ADMIN = "admin"
    INVALID = "invalid"


def allow_group_application(user_id):
    key = f"chess:group-join-attempts:{user_id}"
    if cache.add(key, 1, timeout=60):
        return True
    try:
        return cache.incr(key) <= 10
    except ValueError:
        # The counter can expire between add() and incr().
        return cache.add(key, 1, timeout=60)


@transaction.atomic
def submit_group_application(code, applicant):
    group = RoomGroup.objects.select_for_update().filter(join_code=code).first()
    if group is None:
        return JoinResult.INVALID
    if group.owner_id == applicant.pk:
        return JoinResult.ADMIN

    status = GroupApplication.Status
    application, created = GroupApplication.objects.get_or_create(
        group=group,
        applicant=applicant,
        status__in=(status.PENDING, status.APPROVED),
        defaults={"status": status.PENDING},
    )
    if not created:
        return JoinResult.MEMBER if application.status == status.APPROVED else JoinResult.PENDING

    WorkspaceNotification.objects.create(
        recipient_id=group.owner_id,
        application=application,
        kind=WorkspaceNotification.Kind.GROUP_APPLICATION,
        summary=f"{public_display_name(applicant)} 申請加入「{group.name}」。",
    )
    return JoinResult.SUBMITTED


@transaction.atomic
def decide_group_application(group_id, application_id, administrator, decision):
    group = get_object_or_404(RoomGroup.objects.select_for_update(), pk=group_id, owner=administrator)
    application = get_object_or_404(GroupApplication, pk=application_id, group=group)
    updated = GroupApplication.objects.filter(
        pk=application.pk, status=GroupApplication.Status.PENDING,
    ).update(status=decision)
    if not updated:
        return False

    if decision == GroupApplication.Status.APPROVED:
        kind = WorkspaceNotification.Kind.APPLICATION_APPROVED
        summary = f"你已獲准加入「{group.name}」。"
    else:
        kind = WorkspaceNotification.Kind.APPLICATION_REJECTED
        summary = f"你加入「{group.name}」的申請未獲批准。"
    WorkspaceNotification.objects.create(
        recipient_id=application.applicant_id, application=application, kind=kind, summary=summary,
    )
    return True
