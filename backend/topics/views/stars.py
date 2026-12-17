"""スター。誰がどのテーマに付けたかは本人にしか分からないようにする。"""

from django.db.models import OuterRef, Subquery
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from core.pagination import StandardPagination

from ..models import Star, Topic
from ..serializers import StarStateSerializer, TopicListItemSerializer
from .browse import ORDERING_PARAMETER, wants_star_order


class StarView(APIView):
    """スターを付ける（PUT）・外す（DELETE）。何度呼んでも同じ結果になる。"""

    def _state(self, request, topic: Topic) -> Response:
        return Response(
            {
                "starred": Star.objects.filter(user=request.user, topic=topic).exists(),
                "star_count": Star.objects.filter(topic=topic).count(),
            }
        )

    def _topic(self, request, pk: int) -> Topic:
        return get_object_or_404(Topic.objects.visible_to(request.user), pk=pk)

    @extend_schema(request=None, responses=StarStateSerializer)
    def put(self, request, pk: int):
        topic = self._topic(request, pk)
        Star.objects.get_or_create(user=request.user, topic=topic)
        return self._state(request, topic)

    @extend_schema(request=None, responses=StarStateSerializer)
    def delete(self, request, pk: int):
        topic = self._topic(request, pk)
        Star.objects.filter(user=request.user, topic=topic).delete()
        return self._state(request, topic)


@extend_schema(parameters=[ORDERING_PARAMETER])
class StarListView(generics.ListAPIView):
    """自分がスターを付けたテーマの一覧（標準の順は付けた新しい順、20 件ずつ）。"""

    serializer_class = TopicListItemSerializer
    pagination_class = StandardPagination

    def get_queryset(self):
        user = self.request.user
        starred_at = Star.objects.filter(user=user, topic=OuterRef("pk")).values("created_at")
        queryset = (
            Topic.objects.visible_to(user)
            # stars__user で絞ると数もその人の 1 つだけになるので、副問い合わせで絞る
            .filter(pk__in=Star.objects.filter(user=user).values("topic"))
            .with_stars(user)
            .annotate(starred_at=Subquery(starred_at[:1]))
            .select_related("unit__subject")
        )
        if wants_star_order(self.request):
            return queryset.order_by("-star_count", "-starred_at", "-id")
        return queryset.order_by("-starred_at", "-id")
