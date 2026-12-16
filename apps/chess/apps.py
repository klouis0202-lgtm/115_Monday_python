from django.apps import AppConfig


class ChessConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.chess'
    verbose_name = "西洋棋分析"

    def ready(self):
        from . import group_chat  # Registers image cleanup task and deletion receiver.
