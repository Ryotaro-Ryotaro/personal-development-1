from django.db.models import Count, Prefetch, Q
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, serializers

from .models import Field, Subject, Unit
from .serializers import FieldSerializer, SubjectDetailSerializer, SubjectSerializer


class FieldListView(generics.ListAPIView):
    """分野の一覧（新しい順）。"""

    queryset = Field.objects.all()
    serializer_class = FieldSerializer


class SubjectFilterSerializer(serializers.Serializer):
    year_level = serializers.IntegerField(required=False, min_value=1, max_value=4)
    field = serializers.IntegerField(required=False, min_value=1)


@extend_schema(
    parameters=[
        OpenApiParameter("year_level", OpenApiTypes.INT, description="回生で絞り込む"),
        OpenApiParameter("field", OpenApiTypes.INT, description="分野の id で絞り込む"),
    ]
)
class SubjectListView(generics.ListAPIView):
    """教科の一覧（単元の一覧を含む）。ページ分けはしない。"""

    serializer_class = SubjectSerializer

    def get_queryset(self):
        params = SubjectFilterSerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        queryset = Subject.objects.select_related("field").prefetch_related("units")
        if "year_level" in params.validated_data:
            queryset = queryset.filter(year_level=params.validated_data["year_level"])
        if "field" in params.validated_data:
            queryset = queryset.filter(field_id=params.validated_data["field"])
        return queryset


class SubjectDetailView(generics.RetrieveAPIView):
    """教科と単元の一覧。単元ごとに、その人が見られるテーマの数を付ける。"""

    serializer_class = SubjectDetailSerializer

    def get_queryset(self):
        user = self.request.user
        topic_filter = Q() if user.is_staff else Q(topics__status="published")
        units = Unit.objects.annotate(topic_count=Count("topics", filter=topic_filter))
        return Subject.objects.select_related("field").prefetch_related(
            Prefetch("units", queryset=units)
        )
