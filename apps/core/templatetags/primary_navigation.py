from django import template


register = template.Library()

DESTINATIONS = (
    ("chess:room-list", "我的房間", "rooms"),
    ("chess:group-list", "我的群組", "groups"),
    ("chess:challenge-home", "神諭試煉", "trials"),
    ("core:workspace", "工作區", "workspace"),
)

CHESS_SECTIONS = {
    "room-list": "rooms",
    "room-create": "rooms",
    "room-detail": "rooms",
    "room-rename": "rooms",
    "room-trials": "rooms",
    "room-trial-create": "rooms",
    "game-create": "rooms",
    "game-detail": "rooms",
    "game-replay": "rooms",
    "game-delete": "rooms",
    "group-list": "groups",
    "group-create": "groups",
    "group-detail": "groups",
    "group-rename": "groups",
    "group-room-create": "groups",
    "group-shared-games": "groups",
    "group-game-replay": "groups",
    "weekly-oracle": "groups",
    "challenge-home": "trials",
    "challenge-start": "trials",
    "challenge-group": "trials",
    "challenge-play": "trials",
    "challenge-history": "trials",
    "challenge-delete": "trials",
    "challenge-answer": "trials",
}


@register.inclusion_tag("core/partials/primary_navigation.html", takes_context=True)
def primary_navigation(context):
    request = context.get("request")
    match = getattr(request, "resolver_match", None)
    section = None
    if match and match.namespace == "chess":
        section = CHESS_SECTIONS.get(match.url_name)
    elif match and match.view_name == "core:workspace":
        section = "workspace"
    return {"destinations": DESTINATIONS, "current_section": section}
