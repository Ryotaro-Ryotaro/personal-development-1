"""テーマの保存。

published_at と content_updated_at は、ここだけで付ける（requirements.md 5 章の表）。
"""

import re
from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from catalog.models import Unit

from .models import CheckQuestion, Topic

NEEDS_CHECK_MARK = "【要確認"
# 取り込んだときの図の名前（image:u2t3-fig1 など）。アップロードして image:番号 に直すまで公開しない
UNRESOLVED_FIGURE = re.compile(r"!\[[^\]]*\]\(image:(?!\d+\))")


@dataclass
class QuestionData:
    question: str
    answer: str


@dataclass
class TopicData:
    unit: Unit
    title: str
    order: int
    body: str
    status: str
    questions: list[QuestionData]


def _content_of(title: str, body: str, questions: list[tuple[str, str]]) -> tuple:
    """「中身」として比べるもの: タイトル、本文、確認問題の内容と順番。"""
    return (title, body, tuple(questions))


def _check_publishable(data: TopicData) -> None:
    """【要確認】や図の名前が残っているものは公開しない（docs/content-guide.md）。"""
    if data.status != Topic.Status.PUBLISHED:
        return
    texts = [data.title, data.body] + [t for q in data.questions for t in (q.question, q.answer)]
    if any(NEEDS_CHECK_MARK in t for t in texts):
        raise ValidationError(
            "【要確認】が残っているので公開できません。直してから公開してください。",
            code="needs_check",
        )
    if any(UNRESOLVED_FIGURE.search(t) for t in texts):
        raise ValidationError(
            "図の名前（image:名前）が残っているので公開できません。"
            "図をアップロードして image:番号 に直してください。",
            code="unresolved_figure",
        )


@transaction.atomic
def save_topic(data: TopicData, *, topic: Topic | None = None, user=None) -> Topic:
    """テーマを作るか保存する。確認問題はまとめて置き換える。"""
    _check_publishable(data)
    now = timezone.now()
    new_questions = [(q.question, q.answer) for q in data.questions]

    if topic is None:
        topic = Topic(created_by=user)
        changed = True
    else:
        old_questions = list(
            topic.questions.order_by("order", "id").values_list("question", "answer")
        )
        changed = _content_of(topic.title, topic.body, old_questions) != _content_of(
            data.title, data.body, new_questions
        )

    topic.unit = data.unit
    topic.title = data.title
    topic.order = data.order
    topic.body = data.body
    topic.status = data.status

    if data.status == Topic.Status.PUBLISHED and topic.published_at is None:
        # 初めて公開したとき: 両方を今にする
        topic.published_at = now
        topic.content_updated_at = now
    elif topic.published_at is not None and changed:
        # 一度公開したテーマの中身を変えたとき（下書きに戻している間も同じ）
        topic.content_updated_at = now
    topic.save()

    if changed:
        topic.questions.all().delete()
        CheckQuestion.objects.bulk_create(
            CheckQuestion(topic=topic, order=i, question=q, answer=a)
            for i, (q, a) in enumerate(new_questions, start=1)
        )
    return topic


def touch_content(topic: Topic) -> None:
    """図を足したり消したりしたとき。一度公開したテーマなら最終更新日時を今にする。"""
    if topic.published_at is not None:
        topic.content_updated_at = timezone.now()
        topic.save(update_fields=["content_updated_at", "updated_at"])
