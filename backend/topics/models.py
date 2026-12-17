import uuid
from pathlib import Path

from django.conf import settings
from django.contrib.postgres.indexes import GinIndex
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

    def with_stars(self, user):
        """スターの数（全員の合計）と、その人が付けたかを足す。誰が付けたかは返さない。"""
        return self.annotate(
            star_count=models.Count("stars", distinct=True),
            starred=models.Exists(Star.objects.filter(topic=models.OuterRef("pk"), user=user)),
        )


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
        indexes = [
            GinIndex(fields=["title"], name="topic_title_trgm", opclasses=["gin_trgm_ops"]),
            GinIndex(fields=["body"], name="topic_body_trgm", opclasses=["gin_trgm_ops"]),
        ]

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


def topic_image_path(instance: "TopicImage", filename: str) -> str:
    """保存するファイル名は推測できない名前にする（元のファイル名は使わない）。"""
    ext = Path(filename).suffix.lower()
    return f"topic-images/{instance.topic_id}/{uuid.uuid4().hex}{ext}"


class TopicImage(models.Model):
    """テーマの図。本文からは ![説明](image:番号) で参照する。

    ファイルは公開の URL では配らず、権限を確かめる API（/api/v1/topic-images/{id}/）からだけ配る。
    """

    CONTENT_TYPES = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }

    topic = models.ForeignKey(
        Topic, on_delete=models.CASCADE, related_name="images", verbose_name="テーマ"
    )
    file = models.ImageField("画像", upload_to=topic_image_path)
    alt = models.CharField("説明", max_length=100)
    created_at = models.DateTimeField("作成日時", auto_now_add=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    class Meta:
        verbose_name = "図"
        verbose_name_plural = "図"
        ordering = ("topic", "id")

    def __str__(self) -> str:
        return f"image:{self.pk} {self.alt}"

    @property
    def content_type(self) -> str:
        return self.CONTENT_TYPES.get(
            Path(self.file.name).suffix.lower(), "application/octet-stream"
        )


class Star(models.Model):
    """スター。誰がどのテーマに付けたかは本人にしか見せない。数は数えて全員に見せる。"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="stars",
        verbose_name="ユーザー",
    )
    topic = models.ForeignKey(
        Topic, on_delete=models.CASCADE, related_name="stars", verbose_name="テーマ"
    )
    created_at = models.DateTimeField("付けた日時", auto_now_add=True)

    class Meta:
        verbose_name = "スター"
        verbose_name_plural = "スター"
        constraints = [
            models.UniqueConstraint(fields=["user", "topic"], name="unique_star_per_user_topic")
        ]

    def __str__(self) -> str:
        return f"star {self.topic_id}"
