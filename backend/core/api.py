"""アプリ全体の情報を返す API。"""

from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class SiteInfoSerializer(serializers.Serializer):
    contact_email = serializers.CharField(allow_blank=True)


class SiteInfoView(APIView):
    """利用規約の画面で使う情報。招待されたばかりの人も読めるよう、ログインしなくても返す。

    問い合わせ先のアドレスはリポジトリ（public）に書かず、本番の環境変数から渡す。
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(responses=SiteInfoSerializer)
    def get(self, request):
        return Response({"contact_email": settings.CONTACT_EMAIL})
