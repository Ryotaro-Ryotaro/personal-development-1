from django.conf import settings
from django.db import models

from catalog.models import Unit


class TopicQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=Topic.Status.PUBLISHED)

    def visible_to(self, user):
        """その人が見られるテーマ。下書きは管理者にだけ見える。"""
        if user.is_authenticated and user.is_staff:
            return self
        return self.published()


class Topic(models.Model):
    """テーマ（学習ページ）。本文は Markdown + LaTeX（docs/content-guide.md）。"""

    class Status(models.TextChoices):
        DRAFT = "draft", "下書き"
        PUBLISHED = "published", "公開"

    unit = models.ForeignKey(
        Unit, on_delete=models.PROTECT, related_name="topics", verbose_name="単元"
    )
    title = models.CharField("テーマ名", max_length=100)
    order = models.PositiveIntegerField("並び順", default=0, help_text="小さいほど先に並ぶ")
    body = models.TextField("本文", blank=True)
    status = models.CharField("状態", max_length=20, choices=Status.choices, default=Status.DRAFT)
    # 2 つの日時は topics/services.py だけが付ける（requirements.md 5 章の表）
    published_at = models.DateTimeField("初めて公開した日時", null=True, blank=True)
    content_updated_at = models.DateTimeField("最終更新日時", null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="作成者",
    )
    created_at = models.DateTimeField("作成日時", auto_now_add=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    objects = TopicQuerySet.as_manager()

    class Meta:
        verbose_name = "テーマ"
        verbose_name_plural = "テーマ"
        ordering = ("unit", "order", "id")

    def __str__(self) -> str:
        return self.title

    @property
    def is_published(self) -> bool:
        return self.status == self.Status.PUBLISHED


class CheckQuestion(models.Model):
    """確認問題。「答えを見る」で解答と解説を開くだけで、採点も記録もしない。"""

    topic = models.ForeignKey(
        Topic, on_delete=models.CASCADE, related_name="questions", verbose_name="テーマ"
    )
    order = models.PositiveIntegerField("並び順", default=0)
    question = models.TextField("問題")
    answer = models.TextField("解答と解説")
    created_at = models.DateTimeField("作成日時", auto_now_add=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    class Meta:
        verbose_name = "確認問題"
        verbose_name_plural = "確認問題"
        ordering = ("topic", "order", "id")

    def __str__(self) -> str:
        return f"{self.topic.title} の確認問題 {self.order}"
