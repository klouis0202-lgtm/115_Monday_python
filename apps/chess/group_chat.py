import logging
from io import BytesIO
from uuid import uuid4

from botocore.exceptions import BotoCoreError, ClientError
from celery import shared_task
from django import forms
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.db import DatabaseError, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe
from PIL import Image, ImageOps, UnidentifiedImageError

from apps.accounts.avatars import avatar_response
from apps.accounts.display_names import public_display_name
from apps.core.notifications import notify_group_chat

from .group_membership import group_players, groups_for_player
from .models import GroupChatImageDeletion, GroupChatMessage, RoomGroup


PAGE_SIZE = 30
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_IMAGE_PIXELS = 16_000_000
logger = logging.getLogger(__name__)


class ChatForm(forms.Form):
    request_id = forms.UUIDField()
    text = forms.CharField(max_length=2000, required=False)
    image = forms.FileField(required=False)

    def clean_image(self):
        upload = self.cleaned_data["image"]
        if not upload:
            return None
        if upload.size > MAX_IMAGE_BYTES:
            raise forms.ValidationError("圖片須小於或等於 5 MiB。")
        try:
            with Image.open(upload, formats=("JPEG", "PNG", "WEBP")) as source:
                if source.width * source.height > MAX_IMAGE_PIXELS or getattr(source, "n_frames", 1) != 1:
                    raise forms.ValidationError("圖片尺寸超出上限，或使用了多影格格式。")
                output = BytesIO()
                ImageOps.exif_transpose(source).convert("RGBA").save(output, format="WEBP")
        except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError) as error:
            raise forms.ValidationError("請上傳有效的 JPEG、PNG 或 WebP。") from error
        return ContentFile(output.getvalue())

    def clean(self):
        values = super().clean()
        if not self.errors and not (values["text"] or values["image"]):
            raise forms.ValidationError("請輸入訊息或附上圖片。")
        return values


class ChatPageForm(forms.Form):
    before = forms.IntegerField(required=False, min_value=1, max_value=2**63 - 1)
    after = forms.IntegerField(required=False, min_value=1, max_value=2**63 - 1)

    def clean(self):
        values = super().clean()
        if values.get("before") and values.get("after"):
            raise forms.ValidationError("一次只能指定一個訊息起點。")
        return values


def chat_item(message, *, avatar_allowed):
    profile = getattr(message.author, "profile", None)
    return {
        "id": str(message.pk),
        "author": public_display_name(message.author) if message.author else "已刪除帳號",
        "text": message.text,
        "created_at": message.created_at.isoformat(),
        "image_url": reverse("chess:group-chat-image", args=(message.group_id, message.pk))
        if message.image_key else None,
        "avatar_url": reverse("chess:group-chat-avatar", args=(message.group_id, message.pk))
        if avatar_allowed and profile and profile.avatar_key else None,
    }


def chat_page(request, group):
    form = ChatPageForm(request.GET)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=400)
    messages = group.chat_messages.select_related("author__profile")
    after = form.cleaned_data["after"]
    before = form.cleaned_data["before"]
    if after:
        messages = messages.filter(pk__gt=after).order_by("pk")
    else:
        if before:
            messages = messages.filter(pk__lt=before)
        messages = messages.order_by("-pk")
    rows = list(messages[:PAGE_SIZE + 1])
    page = rows[:PAGE_SIZE]
    if not after:
        page.reverse()
    author_ids = {row.author_id for row in page if row.author_id is not None}
    eligible = set(group_players(group).filter(pk__in=author_ids).values_list("pk", flat=True))
    return JsonResponse({
        "items": [chat_item(row, avatar_allowed=row.author_id in eligible) for row in page],
        "more": len(rows) > PAGE_SIZE,
    })


def send_chat(request, group_id):
    image_key = ""
    get_object_or_404(groups_for_player(request.user), pk=group_id)
    form = ChatForm(request.POST, request.FILES)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=400)
    try:
        with transaction.atomic():
            group = get_object_or_404(RoomGroup.objects.select_for_update(), pk=group_id)
            get_object_or_404(groups_for_player(request.user), pk=group_id)
            request_id = form.cleaned_data["request_id"]
            previous = group.chat_messages.filter(author=request.user, request_id=request_id).first()
            if previous:
                return JsonResponse(chat_item(previous, avatar_allowed=True))
            if image := form.cleaned_data["image"]:
                image_key = f"group-chat/{uuid4().hex}.webp"
                image_key = storages["user_uploads"].save(image_key, image)
            message = group.chat_messages.create(
                author=request.user, request_id=request_id, text=form.cleaned_data["text"], image_key=image_key,
            )
            notify_group_chat(group, message)
    except (DatabaseError, OSError, BotoCoreError, ClientError):
        if image_key:
            GroupChatImageDeletion.objects.get_or_create(image_key=image_key)
        logger.exception("Unable to save group chat message")
        return JsonResponse({"error": "chat_unavailable"}, status=503)
    return JsonResponse(chat_item(message, avatar_allowed=True), status=201)


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def group_chat(request, group_id):
    if request.method == "POST":
        return send_chat(request, group_id)
    group = get_object_or_404(groups_for_player(request.user), pk=group_id)
    return chat_page(request, group)


@never_cache
@login_required
@require_safe
def group_chat_image(request, group_id, message_id):
    group = get_object_or_404(groups_for_player(request.user), pk=group_id)
    message = get_object_or_404(group.chat_messages.exclude(image_key=""), pk=message_id)
    try:
        image = storages["user_uploads"].open(message.image_key, "rb")
    except FileNotFoundError as error:
        raise Http404 from error
    response = FileResponse(image, content_type="image/webp")
    response["X-Content-Type-Options"] = "nosniff"
    return response


@never_cache
@login_required
@require_safe
def group_chat_avatar(request, group_id, message_id):
    group = get_object_or_404(groups_for_player(request.user), pk=group_id)
    message = get_object_or_404(
        group.chat_messages.filter(author__in=group_players(group)).select_related("author__profile"),
        pk=message_id,
    )
    return avatar_response(message.author)


@receiver(post_delete, sender=GroupChatMessage)
def queue_deleted_chat_image(sender, instance, using, **kwargs):
    if instance.image_key:
        GroupChatImageDeletion.objects.using(using).get_or_create(image_key=instance.image_key)


@shared_task(name="chess.clean_group_chat_images")
def clean_group_chat_images():
    for job in GroupChatImageDeletion.objects.order_by("pk")[:50]:
        try:
            storages["user_uploads"].delete(job.image_key)
        except (OSError, BotoCoreError, ClientError):
            logger.exception("Unable to delete group chat image")
        else:
            job.delete()
