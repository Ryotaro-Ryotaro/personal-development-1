"""リフレッシュトークンを Cookie に出し入れする処理。"""

from django.conf import settings
from rest_framework.response import Response
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken


def set_refresh_cookie(response: Response, refresh: str) -> None:
    response.set_cookie(
        settings.REFRESH_COOKIE_NAME,
        refresh,
        max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()),
        path=settings.REFRESH_COOKIE_PATH,
        secure=settings.REFRESH_COOKIE_SECURE,
        httponly=True,
        samesite="Lax",
    )


def delete_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        settings.REFRESH_COOKIE_NAME, path=settings.REFRESH_COOKIE_PATH, samesite="Lax"
    )


def issue_tokens(user) -> tuple[str, str]:
    """ログインした人のアクセストークンとリフレッシュトークンを作る。"""
    refresh = RefreshToken.for_user(user)
    return str(refresh.access_token), str(refresh)


def revoke_all_refresh_tokens(user) -> None:
    """その人のリフレッシュトークンをすべて使えなくする（パスワードを変えたときなど）。"""
    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)
