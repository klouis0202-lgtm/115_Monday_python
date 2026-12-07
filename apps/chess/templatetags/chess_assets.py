from pathlib import PurePosixPath
from urllib.parse import urlsplit, urlunsplit

from django import template
from django.templatetags.static import static


register = template.Library()


@register.simple_tag
def versioned_chess_asset(path, revision):
    url = static(path)
    parts = urlsplit(url)
    if PurePosixPath(parts.path).name != PurePosixPath(path).name:
        # The static storage already put the content version in the filename.
        return url
    query = f'{parts.query}&v={revision}' if parts.query else f'v={revision}'
    return urlunsplit(parts._replace(query=query))
