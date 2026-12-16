import logging
from uuid import uuid4

from botocore.exceptions import BotoCoreError, ClientError
from django.core.files.storage import storages
from django.db import DatabaseError, transaction
from django.http import HttpResponse

from .models import UserProfile


logger = logging.getLogger(__name__)
STORAGE_ERRORS = (BotoCoreError, ClientError, OSError)


class AvatarUpdateError(Exception):
    pass


def avatar_response(player):
    """Read the current avatar after the caller has authorized access to the player."""
    profile = getattr(player, "profile", None)
    if not profile or not profile.avatar_key:
        return HttpResponse(status=404)
    try:
        with storages["user_uploads"].open(profile.avatar_key, "rb") as image:
            return HttpResponse(image.read(), content_type="image/webp")
    except FileNotFoundError:
        return HttpResponse(status=404)
    except STORAGE_ERRORS:
        logger.warning("Could not read avatar for user %s", player.pk, exc_info=True)
        return HttpResponse(status=503)


def delete_avatar(storage, key):
    try:
        storage.delete(key)
    except STORAGE_ERRORS:
        logger.warning("Could not clean up avatar %s", key, exc_info=True)


def update_avatar(user_id, image=None):
    storage = storages["user_uploads"]
    new_key = ""
    if image is not None:
        try:
            new_key = storage.save(f"avatars/{uuid4().hex}.webp", image)
        except STORAGE_ERRORS as exc:
            logger.warning("Could not save avatar for user %s", user_id, exc_info=True)
            raise AvatarUpdateError from exc

    try:
        with transaction.atomic():
            profile, _ = UserProfile.objects.select_for_update().get_or_create(user_id=user_id)
            old_key = profile.avatar_key
            if old_key == new_key:
                return
            profile.avatar_key = new_key
            profile.save(update_fields=["avatar_key"])
            if old_key:
                transaction.on_commit(lambda: delete_avatar(storage, old_key))
    except DatabaseError as exc:
        logger.warning("Could not update avatar for user %s", user_id, exc_info=True)
        if new_key:
            try:
                if not UserProfile.objects.filter(avatar_key=new_key).exists():
                    delete_avatar(storage, new_key)
            except DatabaseError:
                logger.warning("Could not verify avatar reference for %s", new_key, exc_info=True)
        raise AvatarUpdateError from exc
