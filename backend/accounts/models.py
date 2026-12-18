from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models


def normalize_email(email: str) -> str:
    """メールアドレスは大文字・小文字を区別せずに扱うため、すべて小文字にそろえる。"""
    return email.strip().lower()


class UserManager(BaseUserManager["User"]):
    use_in_migrations = True

    def create_user(self, email: str, display_name: str, password: str | None = None, **extra):
        if not email:
            raise ValueError("メールアドレスは必須です")
        user = self.model(email=normalize_email(email), display_name=display_name, **extra)
        # パスワードを渡さないときは「使えないパスワード」にする（招待メールで本人が設定する）
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, display_name: str, password: str | None = None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        return self.create_user(email, display_name, password, **extra)

    def get_by_natural_key(self, username: str | None):
        return self.get(email=normalize_email(username or ""))


class User(AbstractBaseUser, PermissionsMixin):
    """メールアドレスでログインする利用者。username は持たない。"""

    email = models.EmailField("メールアドレス", unique=True)
    display_name = models.CharField("表示名", max_length=30)
    is_staff = models.BooleanField(
        "管理者", default=False, help_text="管理画面と編集画面を使えて、コメントの知らせを受け取る"
    )
    is_active = models.BooleanField(
        "有効", default=True, help_text="外すとログインできなくなる（アカウントは残る）"
    )
    last_home_seen_at = models.DateTimeField("前回ホームを見た時刻", null=True, blank=True)
    created_at = models.DateTimeField("作成日時", auto_now_add=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["display_name"]

    class Meta:
        verbose_name = "ユーザー"
        verbose_name_plural = "ユーザー"

    def __str__(self) -> str:
        return f"{self.display_name} <{self.email}>"

    def save(self, *args, **kwargs):
        self.email = normalize_email(self.email)
        super().save(*args, **kwargs)


class RotatedRefreshToken(models.Model):
    """取り直しで使えなくしたリフレッシュトークンの記録（#87）。

    取り直しの通信が途中で切られる（再読み込み、2 つのタブ）と、ブラウザは新しい Cookie を
    受け取れず、古いトークンを送ってくる。取り直してから短い間だけは、その古いトークンでも
    取り直しを認めるために使う。ログアウトとパスワードの変更では記録を消し、すぐに使えなくする。
    """

    jti = models.CharField("トークンの ID", max_length=255, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    rotated_at = models.DateTimeField("取り直した日時", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "取り直したリフレッシュトークン"
        verbose_name_plural = "取り直したリフレッシュトークン"

    def __str__(self) -> str:
        return f"rotated {self.jti}"
