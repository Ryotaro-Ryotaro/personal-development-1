"""コメントの作成・編集・削除と、管理者へのメール（requirements.md 3-5、8 章、decisions/0010）。"""

import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from core.emails import send_templated_email
from topics.models import Topic

from .models import Comment

logger = logging.getLogger(__name__)
EXCERPT_LENGTH = 200


def notify_admins(comment: Comment) -> None:
    """コメントか返信が付いたことを、管理者（is_staff の全員。書いた本人を除く）にメールで知らせる。

    宛先どうしのアドレスが見えないよう、1 人ずつ送る。送れなくてもコメントは保存されたままにする。
    """
    User = get_user_model()
    recipients = User.objects.filter(is_staff=True, is_active=True).exclude(pk=comment.author_id)
    context = {
        "topic": comment.topic,
        "author_name": comment.author.display_name if comment.author else "（不明）",
        "excerpt": comment.body[:EXCERPT_LENGTH]
        + ("…" if len(comment.body) > EXCERPT_LENGTH else ""),
        "url": f"{settings.FRONTEND_URL}/topics/{comment.topic_id}",
        "is_reply": comment.parent_id is not None,
    }
    for email in recipients.values_list("email", flat=True):
        try:
            send_templated_email("comment_notification", [email], context)
        except Exception:  # メールが送れなくても、コメントの投稿は成功させる
            logger.exception("コメントの知らせを送れませんでした（comment=%s）", comment.pk)


def create_comment(topic: Topic, author, body: str, parent: Comment | None = None) -> Comment:
    """コメントか返信を書く。返信への返信も、一番上のコメントの下に並べる。"""
    if parent is not None and parent.parent_id is not None:
        parent = parent.parent
    comment = Comment.objects.create(topic=topic, author=author, body=body, parent=parent)
    # 保存が確定してから送る（失敗して取り消されたコメントの知らせを送らないため）
    transaction.on_commit(lambda: notify_admins(comment))
    return comment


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


@transaction.atomic
def delete_comments_of(user) -> None:
    """アカウントを消すときの、その人のコメントの後始末（requirements.md 3-6）。

    先に返信を消してから、一番上のコメントを消す。こうすると「自分の返信しか付いていないコメント」は
    行ごと消え、「ほかの人の返信が付いているコメント」だけが「削除されたコメント」として残る。
    """
    for reply in Comment.objects.filter(author=user, parent__isnull=False):
        delete_comment(reply)
    for comment in Comment.objects.filter(author=user, parent__isnull=True):
        delete_comment(comment)
