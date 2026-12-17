"""新着の掲示板（requirements.md 3-4）。"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from django.utils import timezone

from .models import Topic

FIRST_VISIT_DAYS = 14
MAX_ITEMS = 50


@dataclass
class NewsItem:
    kind: str  # "new" か "updated"
    date: datetime
    topic: Topic


def collect_news(user) -> list[NewsItem]:
    """前回ホームを見た時刻より後に公開・更新されたテーマを返し、その時刻を今にする。

    - 基準の時刻は last_home_seen_at。空なら（初めてなら）今から 14 日前
    - 新規: published_at が基準より後
    - 更新: published_at は基準以前で、content_updated_at が基準より後
    - 対象は公開中のテーマだけ（管理者でも下書きは出さない）。日時の新しい順に最大 50 件
    """
    now = timezone.now()
    since = user.last_home_seen_at or now - timedelta(days=FIRST_VISIT_DAYS)
    topics = Topic.objects.published().select_related("unit__subject")

    items = [
        NewsItem("new", topic.published_at, topic)
        for topic in topics.filter(published_at__gt=since)
    ] + [
        NewsItem("updated", topic.content_updated_at, topic)
        for topic in topics.filter(published_at__lte=since, content_updated_at__gt=since)
    ]
    items.sort(key=lambda item: (item.date, item.topic.pk), reverse=True)

    user.last_home_seen_at = now
    user.save(update_fields=["last_home_seen_at", "updated_at"])
    return items[:MAX_ITEMS]
