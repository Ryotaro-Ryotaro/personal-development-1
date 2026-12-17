from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Comment


class CommentBodySerializer(serializers.Serializer):
    body = serializers.CharField(max_length=Comment.MAX_LENGTH, trim_whitespace=False)

    def validate_body(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError("コメントを入力してください。")
        return value


class CommentCreateSerializer(CommentBodySerializer):
    parent = serializers.IntegerField(required=False, allow_null=True)


class ReplySerializer(serializers.ModelSerializer):
    """コメント 1 件。書いた人は表示名だけを返す（メールアドレスや id は返さない）。"""

    author_name = serializers.SerializerMethodField()
    is_mine = serializers.SerializerMethodField()
    can_delete = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = (
            "id",
            "author_name",
            "body",
            "is_deleted",
            "created_at",
            "edited_at",
            "is_mine",
            "can_delete",
        )

    def _user(self):
        return self.context["request"].user

    def get_author_name(self, comment) -> str | None:
        return comment.author.display_name if comment.author else None

    def get_is_mine(self, comment) -> bool:
        return comment.author_id is not None and comment.author_id == self._user().id

    def get_can_delete(self, comment) -> bool:
        if comment.is_deleted:
            return False
        return self.get_is_mine(comment) or self._user().is_staff


class CommentSerializer(ReplySerializer):
    replies = serializers.SerializerMethodField()

    class Meta(ReplySerializer.Meta):
        fields = (*ReplySerializer.Meta.fields, "replies")

    @extend_schema_field(ReplySerializer(many=True))
    def get_replies(self, comment) -> list[dict]:
        return ReplySerializer(comment.replies.all(), many=True, context=self.context).data
