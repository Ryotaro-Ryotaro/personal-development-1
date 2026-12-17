from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from topics.models import Topic

from .models import Comment
from .serializers import (
    CommentBodySerializer,
    CommentCreateSerializer,
    CommentSerializer,
    ReplySerializer,
)
from .services import create_comment, delete_comment, edit_comment


def _visible_topic(request, pk: int) -> Topic:
    return get_object_or_404(Topic.objects.visible_to(request.user), pk=pk)


class CommentListView(APIView):
    """テーマのコメントと返信（どちらも古い順）。ログインした全員が読み書きできる。"""

    def get_throttles(self):
        # 書くときだけ、1 人 1 分 10 回まで
        if self.request.method == "POST":
            self.throttle_scope = "comment"
            return [ScopedRateThrottle()]
        return []

    @extend_schema(responses=CommentSerializer(many=True))
    def get(self, request, pk: int):
        topic = _visible_topic(request, pk)
        replies = Comment.objects.select_related("author").order_by("created_at", "id")
        comments = (
            topic.comments.filter(parent=None)
            .select_related("author")
            .prefetch_related(Prefetch("replies", queryset=replies))
        )
        return Response(CommentSerializer(comments, many=True, context={"request": request}).data)

    @extend_schema(request=CommentCreateSerializer, responses={201: ReplySerializer})
    def post(self, request, pk: int):
        topic = _visible_topic(request, pk)
        serializer = CommentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        parent = None
        if serializer.validated_data.get("parent"):
            parent = get_object_or_404(Comment, pk=serializer.validated_data["parent"], topic=topic)
        comment = create_comment(topic, request.user, serializer.validated_data["body"], parent)
        return Response(
            ReplySerializer(comment, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class CommentDetailView(APIView):
    """自分のコメントの編集と削除。管理者は誰のコメントでも削除できる。"""

    def _comment(self, request, pk: int) -> Comment:
        return get_object_or_404(
            Comment.objects.select_related("author", "parent").filter(
                topic__in=Topic.objects.visible_to(request.user), is_deleted=False
            ),
            pk=pk,
        )

    @extend_schema(request=CommentBodySerializer, responses=ReplySerializer)
    def patch(self, request, pk: int):
        comment = self._comment(request, pk)
        if comment.author_id != request.user.id:
            return Response(
                {"detail": "自分のコメントだけ編集できます。"}, status=status.HTTP_403_FORBIDDEN
            )
        serializer = CommentBodySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        edit_comment(comment, serializer.validated_data["body"])
        return Response(ReplySerializer(comment, context={"request": request}).data)

    @extend_schema(responses={204: None})
    def delete(self, request, pk: int):
        comment = self._comment(request, pk)
        if comment.author_id != request.user.id and not request.user.is_staff:
            return Response(
                {"detail": "自分のコメントだけ削除できます。"}, status=status.HTTP_403_FORBIDDEN
            )
        delete_comment(comment)
        return Response(status=status.HTTP_204_NO_CONTENT)
