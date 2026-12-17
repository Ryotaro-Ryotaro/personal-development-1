from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from ..news import collect_news
from ..serializers import NewsItemSerializer


class NewsView(APIView):
    """新着の掲示板。呼ぶと「前回ホームを見た時刻」が今になる。"""

    @extend_schema(responses=NewsItemSerializer(many=True))
    def get(self, request):
        return Response(NewsItemSerializer(collect_news(request.user), many=True).data)
