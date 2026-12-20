"""本番用の設定（Render の無料のサービス 1 つ。docs/decisions/0012）。

本番の違いは、すべて環境変数で切り替える。秘密の値は Render の環境変数にだけ置く。
Render が自動で入れる環境変数（RENDER_EXTERNAL_HOSTNAME、RENDER_EXTERNAL_URL）も使う。
"""

import re

from .base import *  # noqa: F403
from .base import BASE_DIR, MIDDLEWARE, env

DEBUG = False

# ---- 置き場所（URL） ----

# Render が決めた URL（例: studia.onrender.com）を自動で許可する
RENDER_HOST = env("RENDER_EXTERNAL_HOSTNAME", default="")
ALLOWED_HOSTS = [
    *env.list("DJANGO_ALLOWED_HOSTS", default=[]),
    *([RENDER_HOST] if RENDER_HOST else []),
]
# 管理画面のログイン（フォームの送信）を https の自分の URL から受け付ける
CSRF_TRUSTED_ORIGINS = [f"https://{host}" for host in ALLOWED_HOSTS]
# メールに書くリンクの先（画面も Django が配るので、同じ URL）
FRONTEND_URL = env("FRONTEND_URL", default=env("RENDER_EXTERNAL_URL", default=""))

# ---- https ----

# Render が https を受けてから Django に渡すので、その印（X-Forwarded-Proto）を信じる。
# http から https への転送は Render がする
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
REFRESH_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
SILENCED_SYSTEM_CHECKS = [
    # http から https への転送は Render がするので、Django ではしない
    "security.W008",
    # onrender.com のほかのサブドメインは自分のものではないので、HSTS を広げない
    "security.W005",
    "security.W021",
]

# ---- DB（Neon） ----

# 少しの間つなぎっぱなしにして速くする。Neon が止まって切れていたら、つなぎ直す
DATABASES["default"]["CONN_MAX_AGE"] = 60  # noqa: F405
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True  # noqa: F405

# ---- 画面のファイル（whitenoise） ----

# whitenoise は、Django が静的ファイルを速く配るためのもの（了承済み、designs.md 1-3）
MIDDLEWARE = [MIDDLEWARE[0], "whitenoise.middleware.WhiteNoiseMiddleware", *MIDDLEWARE[1:]]
# React をビルドした dist/ を、URL の / の下で配る
# （/assets/...、/sw.js、/manifest.webmanifest など）
WHITENOISE_ROOT = env.path("FRONTEND_DIST", default=BASE_DIR.parent / "frontend" / "dist")


def _is_immutable(path: str, url: str) -> bool:
    """Vite が名前に中身の印を付けたファイル（/assets/index-AbCd1234.js）は変わらない。

    なので、ブラウザに長く覚えさせる。
    """
    return bool(re.match(r"^/assets/.+-[\w-]{8}\.\w+$", url))


WHITENOISE_IMMUTABLE_FILE_TEST = _is_immutable
# PWA の manifest を正しい種類で返す（Python の既定では種類が分からない）
WHITENOISE_MIMETYPES = {".webmanifest": "application/manifest+json"}

# ---- 図の画像（Backblaze B2） ----

STORAGES = {
    "default": {
        # B2 は Amazon S3 と同じ使い方ができるので、django-storages の S3 用の部品を使う
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": env("AWS_STORAGE_BUCKET_NAME"),
            "endpoint_url": env("AWS_S3_ENDPOINT_URL"),
            "region_name": env("AWS_S3_REGION_NAME"),
            "access_key": env("AWS_ACCESS_KEY_ID"),
            "secret_key": env("AWS_SECRET_ACCESS_KEY"),
            "signature_version": "s3v4",
            # 非公開のバケット。図は Django がログインを確かめてから配るので、公開の URL は使わない
            "default_acl": None,
            "querystring_auth": True,
            "file_overwrite": False,
        },
    },
    "staticfiles": {
        # 管理画面の CSS などに、中身の印を付けて圧縮して配る
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# ---- メール（Gmail の SMTP） ----

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = env("EMAIL_HOST", default="smtp.gmail.com")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
EMAIL_HOST_USER = env("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD")
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default=f"Studia <{EMAIL_HOST_USER}>")
SERVER_EMAIL = DEFAULT_FROM_EMAIL
# 利用規約の問い合わせ先。指定がなければ、送り主の Gmail（管理者のアドレス）にする
CONTACT_EMAIL = env("CONTACT_EMAIL", default=EMAIL_HOST_USER)
EMAIL_TIMEOUT = 20

# ---- そのほか ----

# 本番では OpenAPI のスキーマを管理者にだけ見せる
SPECTACULAR_SETTINGS = {
    **SPECTACULAR_SETTINGS,  # noqa: F405
    "SERVE_PERMISSIONS": ["rest_framework.permissions.IsAdminUser"],
}

# エラーは Render のログ（標準出力）に出す
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {"django": {"handlers": ["console"], "level": "INFO", "propagate": False}},
}
