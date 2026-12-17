"""編集画面の API（管理者だけ）。"""

from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.pagination import StandardPagination
from core.permissions import IsAdmin

from ..models import Topic, TopicImage
from ..serializers import (
    EditorTopicListSerializer,
    EditorTopicSerializer,
    EditorTopicWriteSerializer,
    ImageUploadSerializer,
    UploadedImageSerializer,
)
from ..services import QuestionData, TopicData, save_topic, touch_content

EDITOR_PERMISSIONS = [IsAuthenticated, IsAdmin]


def _topic_data(validated: dict) -> TopicData:
    return TopicData(
        unit=validated["unit"],
        title=validated["title"],
        order=validated["order"],
        body=validated["body"],
        status=validated["status"],
        questions=[QuestionData(**q) for q in validated["questions"]],
    )


def _editor_queryset():
    return Topic.objects.select_related("unit__subject").prefetch_related("questions", "images")


def _save(request, topic: Topic | None, status_code: int) -> Response:
    serializer = EditorTopicWriteSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        saved = save_topic(_topic_data(serializer.validated_data), topic=topic, user=request.user)
    except DjangoValidationError as error:
        return Response(
            {"detail": error.messages[0], "code": getattr(error, "code", None)},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return Response(
        EditorTopicSerializer(_editor_queryset().get(pk=saved.pk)).data, status=status_code
    )


@extend_schema(
    parameters=[OpenApiParameter("status", str, enum=["draft", "published"])],
)
class EditorTopicListView(generics.ListAPIView):
    """テーマの一覧（下書きを含む。新しく直した順、20 件ずつ）と作成。"""

    permission_classes = EDITOR_PERMISSIONS
    serializer_class = EditorTopicListSerializer
    pagination_class = StandardPagination

    def get_queryset(self):
        queryset = Topic.objects.select_related("unit__subject").order_by("-updated_at", "-id")
        status_filter = self.request.query_params.get("status")
        if status_filter in Topic.Status.values:
            queryset = queryset.filter(status=status_filter)
        return queryset

    @extend_schema(request=EditorTopicWriteSerializer, responses={201: EditorTopicSerializer})
    def post(self, request):
        return _save(request, None, status.HTTP_201_CREATED)


class EditorTopicDetailView(APIView):
    """テーマの取得・保存・削除。確認問題はまとめて送り、まとめて置き換える。"""

    permission_classes = EDITOR_PERMISSIONS

    @extend_schema(responses=EditorTopicSerializer)
    def get(self, request, pk: int):
        return Response(EditorTopicSerializer(get_object_or_404(_editor_queryset(), pk=pk)).data)

    @extend_schema(request=EditorTopicWriteSerializer, responses=EditorTopicSerializer)
    def put(self, request, pk: int):
        return _save(request, get_object_or_404(Topic, pk=pk), status.HTTP_200_OK)

    @extend_schema(responses={204: None})
    def delete(self, request, pk: int):
        get_object_or_404(Topic, pk=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class EditorImageUploadView(APIView):
    """テーマに図をアップロードする。保存済みのテーマにだけ付けられる。"""

    permission_classes = EDITOR_PERMISSIONS
    parser_classes = [MultiPartParser]

    @extend_schema(request=ImageUploadSerializer, responses={201: UploadedImageSerializer})
    def post(self, request, pk: int):
        topic = get_object_or_404(Topic, pk=pk)
        serializer = ImageUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        image = TopicImage.objects.create(
            topic=topic,
            file=serializer.validated_data["file"],
            alt=serializer.validated_data["alt"],
        )
        touch_content(topic)
        return Response(UploadedImageSerializer(image).data, status=status.HTTP_201_CREATED)


class EditorImageDetailView(APIView):
    """図を消す（ファイルも消える）。"""

    permission_classes = EDITOR_PERMISSIONS

    @extend_schema(responses={204: None})
    def delete(self, request, pk: int):
        image = get_object_or_404(TopicImage.objects.select_related("topic"), pk=pk)
        topic = image.topic
        image.delete()
        touch_content(topic)
        return Response(status=status.HTTP_204_NO_CONTENT)
