import re

from django.core.exceptions import ValidationError


EMAIL_IN_NAME = re.compile(r"[^\s@]+@(?:(?:[^\s@.]+\.)+[^\s@.]+|localhost\b|\[[^\s\]]+\])", re.IGNORECASE)


def _contains_private_identifier(name, private_username):
    return name.casefold() == private_username.casefold() or EMAIL_IN_NAME.search(name) is not None


def validate_public_display_name(name, *, private_username):
    if name and _contains_private_identifier(name, private_username):
        raise ValidationError("顯示名稱不可包含電子信箱或與私密使用者名稱相同。", code="private_identifier")


def neutral_display_name(user):
    return f"玩家 {user.pk}"


def public_display_name(user):
    profile = getattr(user, "profile", None)
    if profile is None:
        return neutral_display_name(user)

    name = profile.display_name.strip()
    if not name and profile.legacy_username_login:
        name = user.get_username()
    if not name or _contains_private_identifier(name, profile.private_username):
        return neutral_display_name(user)
    return name
