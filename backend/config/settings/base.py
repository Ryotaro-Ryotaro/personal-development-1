"""開発と本番で共通の設定。

環境ごとに違う値はすべて環境変数（.env）から読む。開発用は local.py、本番用は production.py。
"""

from datetime import timedelta
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = False
ALLOWED_HOSTS: list[str] = env.list("DJANGO_ALLOWED_HOSTS", default=[])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    # 外部のライブラリ
    "rest_framework",
    "corsheaders",
    "drf_spectacular",
    "rest_framework_simplejwt.token_blacklist",
    # このアプリ
    "core",
    "accounts",
    "catalog",
    "topics",
    "comments",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {"default": env.db("DATABASE_URL")}

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# 画面とエラーメッセージは日本語、DB は UTC、表示は日本時間
LANGUAGE_CODE = "ja"
TIME_ZONE = "Asia/Tokyo"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# 図の画像。開発中は backend/media/ に保存する（.gitignore 済み）
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"


def b2_storage() -> dict:
    """図の画像を Backblaze B2 に保存する設定。

    本番（production.py）と、PC から本番につなぐ設定（remote.py）で使う。
    """
    return {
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
    }


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# 招待とパスワード再設定のリンクの有効期限（3 日）
PASSWORD_RESET_TIMEOUT = 60 * 60 * 24 * 3

# メールや画面のリンクに使う、React の画面の URL
FRONTEND_URL = env("FRONTEND_URL", default="http://localhost:5173")

EMAIL_HOST = env("EMAIL_HOST", default="localhost")
EMAIL_PORT = env.int("EMAIL_PORT", default=1025)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=False)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="Studia <noreply@localhost>")

# 利用規約に書く問い合わせ先（管理者のメールアドレス）。
# リポジトリ（public）には書かず、環境変数で渡す
CONTACT_EMAIL = env("CONTACT_EMAIL", default="")

# 本番でフロントと API のドメインが分かれたときだけ使う
CORS_ALLOWED_ORIGINS: list[str] = env.list("CORS_ALLOWED_ORIGINS", default=[])

REST_FRAMEWORK = {
    # ログインしていない人には何も見せない（API ごとに緩めるときは明示する）
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    # 回数制限（ScopedRateThrottle）。ログインしていなければ IP ごと、していれば人ごとに数える
    "DEFAULT_THROTTLE_RATES": {
        "login": "10/min",
        "password_reset": "10/min",
        "comment": "10/min",
    },
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # ページ分けは、決めた 3 つの一覧（検索、スター、編集の一覧）だけで個別に指定する
    "DEFAULT_PAGINATION_CLASS": None,
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Studia API",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    # リフレッシュのたびに新しいリフレッシュトークンを出し、古いものは使えなくする
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# リフレッシュトークンを入れる Cookie。JavaScript からは読めない（httpOnly）
REFRESH_COOKIE_NAME = "refresh_token"
REFRESH_COOKIE_PATH = "/api/v1/auth/"
REFRESH_COOKIE_SECURE = env.bool("REFRESH_COOKIE_SECURE", default=True)
