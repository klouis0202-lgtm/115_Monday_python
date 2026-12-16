"""Production Django settings for the local classroom Compose project."""

from .prod import *


# Gunicorn is not published on the host. Cloudflare sets this header at the edge.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# The container's health probe is local. Website traffic still redirects to HTTPS.
SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]

CELERY_BEAT_SCHEDULE = {
    **CELERY_BEAT_SCHEDULE,
    'recover-interrupted-game-reviews': {
        'task': 'apps.chess.tasks.recover_game_reviews',
        'schedule': 30.0,
        'options': {'expires': 25},
    },
}
