from rest_framework import serializers

from .models import Field, Subject, Unit


class FieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = Field
        fields = ("id", "name")


class UnitSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Unit
        fields = ("id", "title", "order")


class SubjectSerializer(serializers.ModelSerializer):
    """ホームの教科の一覧。クリックで開く単元の一覧も含める。"""

    field = FieldSerializer()
    term_label = serializers.CharField(source="get_term_display")
    units = UnitSummarySerializer(many=True)

    class Meta:
        model = Subject
        fields = ("id", "name", "year_level", "term", "term_label", "field", "units")


class SubjectRefSerializer(serializers.ModelSerializer):
    """パンくずに使う教科。"""

    class Meta:
        model = Subject
        fields = ("id", "name")


class UnitWithTopicCountSerializer(serializers.ModelSerializer):
    topic_count = serializers.IntegerField()

    class Meta:
        model = Unit
        fields = ("id", "title", "order", "topic_count")


class SubjectDetailSerializer(SubjectSerializer):
    units = UnitWithTopicCountSerializer(many=True)
