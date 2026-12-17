"""閲覧用の API（ログインした全員）。下書きは管理者にだけ見せる。"""

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Unit

from ..models import Topic
from ..serializers import TopicDetailSerializer, UnitDetailSerializer


class UnitDetailView(APIView):
    """単元と、その単元のテーマの一覧。"""

    @extend_schema(responses=UnitDetailSerializer)
    def get(self, request, pk: int):
        unit = get_object_or_404(Unit.objects.select_related("subject"), pk=pk)
        topics = Topic.objects.visible_to(request.user).filter(unit=unit).order_by("order", "id")
        return Response(UnitDetailSerializer(unit, context={"topics": topics}).data)


class TopicDetailView(generics.RetrieveAPIView):
    """テーマ（学習ページ）。下書きは管理者以外には 404。"""

    serializer_class = TopicDetailSerializer

    def get_queryset(self):
        return (
            Topic.objects.visible_to(self.request.user)
            .select_related("unit__subject")
            .prefetch_related("questions")
        )
