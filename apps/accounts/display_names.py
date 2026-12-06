import re


EMAIL_IN_NAME = re.compile(r"[^\s@]+@(?:(?:[^\s@.]+\.)+[^\s@.]+|localhost\b|\[[^\s\]]+\])", re.IGNORECASE)


def neutral_display_name(user):
    return f"玩家 {user.pk}"


def public_display_name(user):
    profile = getattr(user, "profile", None)
    if profile is None:
        return neutral_display_name(user)

    name = profile.display_name.strip()
    if not name and profile.legacy_username_login:
        name = user.get_username()
    if not name or name.casefold() == profile.private_username.casefold() or EMAIL_IN_NAME.search(name):
        return neutral_display_name(user)
    return name
