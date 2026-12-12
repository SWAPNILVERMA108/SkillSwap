from django.apps import AppConfig


class SkillSwapConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'skillswap'
    verbose_name = 'SkillSwap Core'

    def ready(self):
        import skillswap.signals  # noqa