from drf_spectacular.utils import extend_schema_field
from PIL import Image
from rest_framework import serializers

from catalog.models import Unit
from catalog.serializers import SubjectRefSerializer

from .models import CheckQuestion, Topic, TopicImage


class UnitRefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Unit
        fields = ("id", "title")


class TopicSummarySerializer(serializers.ModelSerializer):
    """単元のページのテーマの一覧。"""

    star_count = serializers.IntegerField(read_only=True)
    starred = serializers.BooleanField(read_only=True)

    class Meta:
        model = Topic
        fields = ("id", "title", "order", "status", "content_updated_at", "star_count", "starred")


class UnitDetailSerializer(serializers.ModelSerializer):
    subject = SubjectRefSerializer()
    topics = serializers.SerializerMethodField()

    class Meta:
        model = Unit
        fields = ("id", "title", "subject", "topics")

    @extend_schema_field(TopicSummarySerializer(many=True))
    def get_topics(self, unit) -> list[dict]:
        return TopicSummarySerializer(self.context["topics"], many=True).data


class CheckQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CheckQuestion
        fields = ("id", "order", "question", "answer")


class TopicImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = TopicImage
        fields = ("id", "alt")


class TopicDetailSerializer(serializers.ModelSerializer):
    """テーマのページ。パンくず用の教科と単元を含める。"""

    unit = UnitRefSerializer()
    subject = SubjectRefSerializer(source="unit.subject")
    questions = CheckQuestionSerializer(many=True)
    images = TopicImageSerializer(many=True)
    star_count = serializers.IntegerField(read_only=True)
    starred = serializers.BooleanField(read_only=True)

    class Meta:
        model = Topic
        fields = (
            "id",
            "title",
            "body",
            "status",
            "published_at",
            "content_updated_at",
            "unit",
            "subject",
            "questions",
            "images",
            "star_count",
            "starred",
        )


# ---- 編集画面（管理者だけ） ----


class EditorTopicListSerializer(serializers.ModelSerializer):
    unit = UnitRefSerializer()
    subject = SubjectRefSerializer(source="unit.subject")

    class Meta:
        model = Topic
        fields = ("id", "title", "status", "unit", "subject", "updated_at", "content_updated_at")


class EditorQuestionSerializer(serializers.Serializer):
    question = serializers.CharField(trim_whitespace=False)
    answer = serializers.CharField(trim_whitespace=False)

    def validate_question(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError("問題を入力してください。")
        return value

    def validate_answer(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError("解答と解説を入力してください。")
        return value


class EditorTopicWriteSerializer(serializers.Serializer):
    unit = serializers.PrimaryKeyRelatedField(queryset=Unit.objects.all())
    title = serializers.CharField(max_length=100)
    order = serializers.IntegerField(min_value=0, default=0)
    body = serializers.CharField(allow_blank=True, trim_whitespace=False, default="")
    status = serializers.ChoiceField(choices=Topic.Status.choices)
    questions = EditorQuestionSerializer(many=True, default=list)


class EditorTopicSerializer(serializers.ModelSerializer):
    unit = UnitRefSerializer()
    subject = SubjectRefSerializer(source="unit.subject")
    questions = CheckQuestionSerializer(many=True)
    images = TopicImageSerializer(many=True)

    class Meta:
        model = Topic
        fields = (
            "id",
            "unit",
            "subject",
            "title",
            "order",
            "body",
            "status",
            "published_at",
            "content_updated_at",
            "updated_at",
            "questions",
            "images",
        )


class ImageUploadSerializer(serializers.Serializer):
    """図のアップロード。PNG、JPEG、WebP の 1 枚 5MB まで。SVG は受け付けない。"""

    MAX_SIZE = 5 * 1024 * 1024
    FORMATS = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp"}

    file = serializers.FileField()
    alt = serializers.CharField(max_length=100)

    def validate_file(self, file):
        if file.size > self.MAX_SIZE:
            raise serializers.ValidationError("画像は 1 枚 5MB までです。")
        try:
            # 拡張子ではなく中身で確かめる（拡張子だけ .png の別のファイルを通さない）
            with Image.open(file) as image:
                image_format = image.format
                image.verify()
        except Exception as error:  # Pillow は壊れた画像でいろいろな例外を出す
            raise serializers.ValidationError(
                "画像として読み込めません。PNG、JPEG、WebP の画像を選んでください。"
            ) from error
        if image_format not in self.FORMATS:
            raise serializers.ValidationError("PNG、JPEG、WebP の画像だけ使えます。")
        file.seek(0)
        # 保存する拡張子は、中身の形式から決める
        file.name = f"upload{self.FORMATS[image_format]}"
        return file


class UploadedImageSerializer(serializers.ModelSerializer):
    markdown = serializers.SerializerMethodField()

    class Meta:
        model = TopicImage
        fields = ("id", "alt", "markdown")

    def get_markdown(self, image) -> str:
        """本文に貼る文字列。"""
        return f"![{image.alt}](image:{image.pk})"


# ---- スター ----


class StarStateSerializer(serializers.Serializer):
    starred = serializers.BooleanField()
    star_count = serializers.IntegerField()


class TopicListItemSerializer(serializers.ModelSerializer):
    """スターの一覧と検索結果のテーマ。どこのテーマかが分かるよう、教科と単元を付ける。"""

    unit = UnitRefSerializer()
    subject = SubjectRefSerializer(source="unit.subject")
    star_count = serializers.IntegerField(read_only=True)
    starred = serializers.BooleanField(read_only=True)

    class Meta:
        model = Topic
        fields = (
            "id",
            "title",
            "status",
            "content_updated_at",
            "unit",
            "subject",
            "star_count",
            "starred",
        )


# ---- 新着 ----


class NewsTopicSerializer(serializers.ModelSerializer):
    unit = UnitRefSerializer()
    subject = SubjectRefSerializer(source="unit.subject")

    class Meta:
        model = Topic
        fields = ("id", "title", "unit", "subject")


class NewsItemSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=[("new", "新規"), ("updated", "更新")])
    date = serializers.DateTimeField()
    topic = NewsTopicSerializer()
