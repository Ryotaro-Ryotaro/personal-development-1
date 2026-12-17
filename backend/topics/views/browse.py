"""閲覧用の API（ログインした全員）。下書きは管理者にだけ見せる。"""

from django.http import FileResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Unit

from ..models import Topic, TopicImage
from ..serializers import TopicDetailSerializer, UnitDetailSerializer


def wants_star_order(request) -> bool:
    """?ordering=stars なら「スターが多い順」。それ以外は標準の順。"""
    return request.query_params.get("ordering") == "stars"


ORDERING_PARAMETER = OpenApiParameter(
    "ordering", str, enum=["stars"], description="stars ならスターが多い順"
)


class UnitDetailView(APIView):
    """単元と、その単元のテーマの一覧（標準の順は番号順）。"""

    @extend_schema(parameters=[ORDERING_PARAMETER], responses=UnitDetailSerializer)
    def get(self, request, pk: int):
        unit = get_object_or_404(Unit.objects.select_related("subject"), pk=pk)
        topics = Topic.objects.visible_to(request.user).filter(unit=unit).with_stars(request.user)
        if wants_star_order(request):
            topics = topics.order_by("-star_count", "order", "id")
        else:
            topics = topics.order_by("order", "id")
        return Response(UnitDetailSerializer(unit, context={"topics": topics}).data)


class TopicDetailView(generics.RetrieveAPIView):
    """テーマ（学習ページ）。下書きは管理者以外には 404。"""

    serializer_class = TopicDetailSerializer

    def get_queryset(self):
        return (
            Topic.objects.visible_to(self.request.user)
            .with_stars(self.request.user)
            .select_related("unit__subject")
            .prefetch_related("questions", "images")
        )


class TopicImageView(APIView):
    """図の画像そのもの。そのテーマを見られる人にだけ配る（下書きのテーマの図は管理者だけ）。"""

    @extend_schema(responses={(200, "image/*"): OpenApiTypes.BINARY})
    def get(self, request, pk: int):
        image = get_object_or_404(
            TopicImage.objects.filter(topic__in=Topic.objects.visible_to(request.user)), pk=pk
        )
        response = FileResponse(image.file.open("rb"), content_type=image.content_type)
        # ログインした人だけの画像なので、共有のキャッシュ（プロキシなど）には残さない
        response["Cache-Control"] = "private, max-age=3600"
        return response
