# seed_growers/apps.py
from django.apps import AppConfig

class SeedGrowersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "seed_growers"

    def ready(self):
        from . import signals   # noqa: F401  — এটাই signal register করে