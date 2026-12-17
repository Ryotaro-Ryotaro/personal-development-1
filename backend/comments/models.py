from django.conf import settings
from django.db import models

from topics.models import Topic


class Comment(models.Model):
    """テーマへのコメント（指摘、誤植など）。返信は 1 段だけで、parent は常に一番上のコメント。"""

    MAX_LENGTH = 2000

    topic = models.ForeignKey(
        Topic, on_delete=models.CASCADE, related_name="comments", verbose_name="テーマ"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="comments",
        verbose_name="書いた人",
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="replies",
        verbose_name="返信先",
    )
    body = models.TextField("本文", blank=True)
    is_deleted = models.BooleanField(
        "削除済み",
        default=False,
        help_text="返信が付いているので「削除されたコメント」と表示だけ残す",
    )
    edited_at = models.DateTimeField("最後に編集した日時", null=True, blank=True)
    created_at = models.DateTimeField("作成日時", auto_now_add=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    class Meta:
        verbose_name = "コメント"
        verbose_name_plural = "コメント"
        ordering = ("created_at", "id")

    def __str__(self) -> str:
        return f"comment {self.pk} on {self.topic_id}"
