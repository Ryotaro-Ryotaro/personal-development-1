from django.contrib.postgres.indexes import GinIndex
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models

# 読みがな: ひらがな、長音（ー）、数字、英字、空白だけ。漢字やカタカナはあいうえお順に並ばないため
kana_validator = RegexValidator(
    r"^[ぁ-ゖー0-9A-Za-z ・　]+$",
    "読みがなはひらがなで入力してください（数字と英字は使えます）。",
)


class Field(models.Model):
    """分野（専門、数学、物理など）。管理者が追加する。"""

    name = models.CharField("分野名", max_length=30, unique=True)
    created_at = models.DateTimeField("作成日時", auto_now_add=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    class Meta:
        verbose_name = "分野"
        verbose_name_plural = "分野"
        # 新しく作った分野ほど先に並べる
        ordering = ("-created_at", "-id")

    def __str__(self) -> str:
        return self.name


class Subject(models.Model):
    """教科。"""

    class Term(models.TextChoices):
        FIRST = "first", "前期"
        SECOND = "second", "後期"
        FULL_YEAR = "full_year", "通年"
        INTENSIVE = "intensive", "集中"

    name = models.CharField("教科名", max_length=50)
    name_kana = models.CharField(
        "読みがな", max_length=100, validators=[kana_validator], help_text="あいうえお順に使う"
    )
    year_level = models.PositiveSmallIntegerField(
        "回生", validators=[MinValueValidator(1), MaxValueValidator(4)]
    )
    term = models.CharField("学期", max_length=20, choices=Term.choices)
    field = models.ForeignKey(
        Field, on_delete=models.PROTECT, related_name="subjects", verbose_name="分野"
    )
    created_at = models.DateTimeField("作成日時", auto_now_add=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    class Meta:
        verbose_name = "教科"
        verbose_name_plural = "教科"
        # 回生の低い順 → 同じ回生なら分野ごと（分野は新しい順）→ 読みがなの順
        ordering = ("year_level", "-field__created_at", "field_id", "name_kana", "id")
        # 検索（部分一致）を速くする pg_trgm のインデックス
        indexes = [GinIndex(fields=["name"], name="subject_name_trgm", opclasses=["gin_trgm_ops"])]

    def __str__(self) -> str:
        return self.name


class Unit(models.Model):
    """単元。教科の中で、管理者が付けた番号の順に並べる。"""

    subject = models.ForeignKey(
        Subject, on_delete=models.PROTECT, related_name="units", verbose_name="教科"
    )
    title = models.CharField("単元名", max_length=100)
    order = models.PositiveIntegerField("並び順", default=0, help_text="小さいほど先に並ぶ")
    created_at = models.DateTimeField("作成日時", auto_now_add=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    class Meta:
        verbose_name = "単元"
        verbose_name_plural = "単元"
        ordering = ("subject", "order", "id")
        indexes = [GinIndex(fields=["title"], name="unit_title_trgm", opclasses=["gin_trgm_ops"])]

    def __str__(self) -> str:
        return f"{self.subject.name} / {self.title}"
