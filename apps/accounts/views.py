import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.storage import storages
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from apps.chess.room_cache import invalidate_room_lists

from .avatars import STORAGE_ERRORS, AvatarUpdateError, update_avatar
from .display_names import neutral_display_name, public_display_name
from .forms import AvatarUploadForm, DisplayNameForm
from .models import UserProfile


logger = logging.getLogger(__name__)


@never_cache
@login_required
@require_safe
def read_avatar(request):
    profile = getattr(request.user, "profile", None)
    if not profile or not profile.avatar_key:
        return HttpResponse(status=404)
    try:
        with storages["user_uploads"].open(profile.avatar_key, "rb") as image:
            return HttpResponse(image.read(), content_type="image/webp")
    except FileNotFoundError:
        return HttpResponse(status=404)
    except STORAGE_ERRORS:
        logger.warning("Could not read avatar for user %s", request.user.pk, exc_info=True)
        return HttpResponse(status=503)


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def edit_display_name(request):
    user = request.user
    profile = getattr(user, "profile", None)
    action = request.POST.get("action", "display_name") if request.method == "POST" else None
    avatar_form = AvatarUploadForm(
        request.POST if action == "avatar_upload" else None,
        request.FILES if action == "avatar_upload" else None,
    )
    if action == "avatar_remove" or (action == "avatar_upload" and avatar_form.is_valid()):
        image = avatar_form.cleaned_data["avatar"] if action == "avatar_upload" else None
        try:
            update_avatar(user.pk, image)
        except AvatarUpdateError:
            error = "暫時無法更新大頭貼，請稍後再試。"
            if action == "avatar_upload":
                avatar_form.add_error(None, error)
            else:
                messages.error(request, error)
        else:
            messages.success(request, "已更新大頭貼。" if image else "已移除大頭貼。")
            return redirect("accounts:display_name")
    form = DisplayNameForm(
        request.POST if action == "display_name" else None,
        private_username=getattr(profile, "private_username", "") or user.email,
        initial={"display_name": public_display_name(user)},
    )
    if action == "display_name" and form.is_valid():
        name = form.cleaned_data["display_name"] or neutral_display_name(user)
        user_id = user.pk
        with transaction.atomic():
            UserProfile.objects.update_or_create(user_id=user_id, defaults={"display_name": name})
            transaction.on_commit(lambda: invalidate_room_lists(user_id))
        return redirect("chess:room-list")
    return render(request, "account/display_name.html", {"form": form, "avatar_form": avatar_form})
