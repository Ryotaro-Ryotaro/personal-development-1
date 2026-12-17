"""コメントの作成・編集・削除（requirements.md 3-5、decisions/0010）。"""

from django.db import transaction
from django.utils import timezone

from topics.models import Topic

from .models import Comment


def create_comment(topic: Topic, author, body: str, parent: Comment | None = None) -> Comment:
    """コメントか返信を書く。返信への返信も、一番上のコメントの下に並べる。"""
    if parent is not None and parent.parent_id is not None:
        parent = parent.parent
    return Comment.objects.create(topic=topic, author=author, body=body, parent=parent)


def edit_comment(comment: Comment, body: str) -> Comment:
    comment.body = body
    comment.edited_at = timezone.now()
    comment.save(update_fields=["body", "edited_at", "updated_at"])
    return comment


@transaction.atomic
def delete_comment(comment: Comment) -> None:
    """コメントを消す。

    - 返信が付いている一番上のコメントは、本文と書いた人を消して「削除されたコメント」として残す
    - それ以外（返信のないコメント、返信）は行ごと消す
    - 「削除されたコメント」の返信がすべて消えたら、そのコメントも行ごと消す
    """
    if comment.parent_id is None:
        if comment.replies.exists():
            comment.body = ""
            comment.author = None
            comment.is_deleted = True
            comment.edited_at = None
            comment.save(update_fields=["body", "author", "is_deleted", "edited_at", "updated_at"])
        else:
            comment.delete()
        return

    root = comment.parent
    comment.delete()
    if root.is_deleted and not root.replies.exists():
        root.delete()
