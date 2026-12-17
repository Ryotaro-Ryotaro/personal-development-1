"""アカウントの手続き（招待、パスワードの設定・再設定・変更、アカウントの削除）。"""

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from core.emails import send_templated_email

from .models import User, normalize_email
from .tokens import revoke_all_refresh_tokens

INVALID_LINK = "リンクが無効か、有効期限が切れています。"


def _password_link(user: User, kind: str) -> str:
    """招待（invite）か再設定（password-reset）の画面へのリンクを作る。"""
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    return f"{settings.FRONTEND_URL}/{kind}/{uid}/{token}"


def _link_days() -> int:
    return settings.PASSWORD_RESET_TIMEOUT // (60 * 60 * 24)


def send_invitation(user: User) -> None:
    """招待メールを送る。リンクからパスワードを設定するとログインできるようになる。"""
    send_templated_email(
        "invitation",
        [user.email],
        {"user": user, "link": _password_link(user, "invite"), "days": _link_days()},
    )


def send_password_reset(email: str) -> None:
    """パスワード再設定のメールを送る。

    アカウントがあるかどうかを外から分からなくするため、送る相手がいなくても何もしないだけで、
    呼び出し側には同じ応答を返させる。まだパスワードを設定していない（招待中の）人には送らない。
    """
    user = User.objects.filter(email=normalize_email(email), is_active=True).first()
    if user is None or not user.has_usable_password():
        return
    send_templated_email(
        "password_reset",
        [user.email],
        {"user": user, "link": _password_link(user, "password-reset"), "days": _link_days()},
    )


def get_user_from_link(uidb64: str, token: str) -> User | None:
    """リンクの uid と token が正しく、期限内で、まだ使われていなければ、その人を返す。"""
    try:
        pk = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=pk, is_active=True)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return None
    if not default_token_generator.check_token(user, token):
        return None
    return user


def set_password_from_link(uidb64: str, token: str, new_password: str) -> User:
    """招待と再設定のリンクから、新しいパスワードを設定する。

    パスワードが変わるとトークンが無効になるので、同じリンクは 2 回使えない（Django 標準の仕組み）。
    ほかの端末のログインも切る。
    """
    user = get_user_from_link(uidb64, token)
    if user is None:
        raise ValidationError(INVALID_LINK, code="invalid_link")
    validate_password(new_password, user)
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])
    revoke_all_refresh_tokens(user)
    return user


def change_password(user: User, current_password: str, new_password: str) -> None:
    """今のパスワードを確かめてから、新しいパスワードにする。ほかの端末のログインは切る。"""
    if not user.check_password(current_password):
        raise ValidationError("今のパスワードが違います。", code="wrong_password")
    validate_password(new_password, user)
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])
    revoke_all_refresh_tokens(user)


@transaction.atomic
def delete_account(user: User) -> None:
    """アカウントを削除する。本人の削除（設定画面）も管理画面からの削除も、必ずここを通す。

    消すもの（requirements.md 3-6）: アカウント、その人のスター、その人のコメント。
    返信が付いているコメントは「削除されたコメント」として表示だけ残す。
    """
    from comments.services import delete_comments_of
    from topics.models import Star

    revoke_all_refresh_tokens(user)
    # スターは消す（ページのスターの数も減る）
    Star.objects.filter(user=user).delete()
    # コメントは消す。ほかの人の返信が付いているものは「削除されたコメント」として残す
    delete_comments_of(user)
    user.delete()
