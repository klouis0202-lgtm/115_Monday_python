from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from apps.chess.room_cache import invalidate_room_lists

from .display_names import neutral_display_name, public_display_name
from .forms import DisplayNameForm
from .models import UserProfile


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def edit_display_name(request):
    user = request.user
    profile = getattr(user, "profile", None)
    form = DisplayNameForm(
        request.POST if request.method == "POST" else None,
        private_username=getattr(profile, "private_username", "") or user.email,
        initial={"display_name": public_display_name(user)},
    )
    if request.method == "POST" and form.is_valid():
        name = form.cleaned_data["display_name"] or neutral_display_name(user)
        user_id = user.pk
        with transaction.atomic():
            UserProfile.objects.update_or_create(user_id=user_id, defaults={"display_name": name})
            transaction.on_commit(lambda: invalidate_room_lists(user_id))
        return redirect("chess:room-list")
    return render(request, "account/display_name.html", {"form": form})
