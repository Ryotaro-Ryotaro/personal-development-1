"""開発用の設定。メールは Mailpit（localhost:1025）に届く。"""

from .base import *  # noqa: F403

DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

# 開発中は http なので Secure を外す（本番は https で Secure にする）
REFRESH_COOKIE_SECURE = False

# API の型を作るため、開発中は誰でも OpenAPI のスキーマを取れる
SPECTACULAR_SETTINGS = {
    **SPECTACULAR_SETTINGS,  # noqa: F405
    "SERVE_PERMISSIONS": ["rest_framework.permissions.AllowAny"],
}
