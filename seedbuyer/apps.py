
# seedbuyer/apps.py
from django.apps import AppConfig

class SeedbuyerConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "seedbuyer"

    def ready(self):
        from . import signals  # noqa: F401   ← signal register        