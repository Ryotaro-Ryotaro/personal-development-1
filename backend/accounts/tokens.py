"""リフレッシュトークンを Cookie に出し入れする処理。"""

from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.state import token_backend
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from .models import RotatedRefreshToken, User

# 取り直してから、この間だけは古いリフレッシュトークンでも取り直しを認める（#87）
REUSE_GRACE = timedelta(seconds=60)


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
    # 取り直しの猶予も認めない
    RotatedRefreshToken.objects.filter(user=user).delete()


def _active_user(user_id) -> User | None:
    return User.objects.filter(pk=user_id, is_active=True).first()


def rotate_refresh_token(raw: str) -> User | None:
    """Cookie のリフレッシュトークンを確かめ、使えなくして、その人を返す。使えなければ None。

    取り直しの通信が途中で切られて、ブラウザが新しい Cookie を受け取れなかったときのため、
    取り直してから REUSE_GRACE の間は、同じ古いトークンでも認める。
    """
    try:
        token = RefreshToken(raw)  # 署名、期限、ブラックリストを確かめる
    except TokenError:
        return _user_within_grace(raw)

    user = _active_user(token.payload.get("user_id"))
    if user is None:
        return None
    token.blacklist()
    now = timezone.now()
    RotatedRefreshToken.objects.get_or_create(jti=token.payload["jti"], defaults={"user": user})
    # 猶予の過ぎた記録は、ついでに片付ける
    RotatedRefreshToken.objects.filter(rotated_at__lt=now - REUSE_GRACE).delete()
    return user


def logout_refresh_token(raw: str) -> None:
    """ログアウト。そのトークンを使えなくし、その人の取り直しの猶予もなくす。"""
    try:
        payload = token_backend.decode(raw, verify=True)
    except Exception:
        return
    try:
        RefreshToken(raw).blacklist()
    except TokenError:
        pass  # すでに使えない（取り直し済みなど）
    RotatedRefreshToken.objects.filter(user_id=payload.get("user_id")).delete()


def _user_within_grace(raw: str) -> User | None:
    """ブラックリストに入っていても、取り直したばかり（ログアウトやパスワードの変更ではない）なら認める。"""
    try:
        payload = token_backend.decode(raw, verify=True)  # 署名と期限は確かめる
    except Exception:
        return None
    if payload.get("token_type") != "refresh":
        return None
    rotated = RotatedRefreshToken.objects.filter(
        jti=payload.get("jti"), rotated_at__gte=timezone.now() - REUSE_GRACE
    ).first()
    if rotated is None:
        return None
    return _active_user(rotated.user_id)
