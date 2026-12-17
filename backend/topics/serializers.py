from drf_spectacular.utils import extend_schema_field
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

    class Meta:
        model = Topic
        fields = ("id", "title", "order", "status", "content_updated_at")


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
