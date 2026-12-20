"""PC から本番の DB と図の置き場（Backblaze B2）につなぐ設定。取り込み（import_topics）に使う。

Render の無料プランではサーバーの中でコマンドを打てないので、PC から本番に向けて実行する。
接続先と鍵は、リポジトリ直下の .env.local（Git の対象外）から読む。値は docs/setup.md の 7-6。

使い方（backend/ で）:
    DJANGO_SETTINGS_MODULE=config.settings.remote uv run python manage.py import_topics ...
"""

import environ

from .base import *  # noqa: F403
from .base import BASE_DIR, b2_storage, env

environ.Env.read_env(BASE_DIR.parent / ".env.local")

DEBUG = False
ALLOWED_HOSTS: list[str] = []

# 本番の DB。Neon の接続のまとめ役（プール）を通さず、直接つなぐ
DATABASES = {"default": env.db("DATABASE_URL_UNPOOLED")}

STORAGES = {
    "default": b2_storage(),
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
