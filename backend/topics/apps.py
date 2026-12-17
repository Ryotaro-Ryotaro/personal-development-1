from django.apps import AppConfig


class TopicsConfig(AppConfig):
    name = "topics"
    verbose_name = "テーマ（学習ページ）"

    def ready(self):
        from . import signals  # noqa: F401
