"""検索。教科名・単元名・テーマ名・本文のどれかに部分一致した、見られるテーマを探す。"""

from django.db.models import Q, QuerySet

from .models import Topic

# 標準の順: 教科の並び順 → 単元の番号 → テーマの番号
DEFAULT_ORDER = (
    "unit__subject__year_level",
    "-unit__subject__field__created_at",
    "unit__subject__field_id",
    "unit__subject__name_kana",
    "unit__subject_id",
    "unit__order",
    "unit_id",
    "order",
    "id",
)


def search_topics(user, q: str, *, by_stars: bool = False) -> QuerySet[Topic]:
    q = q.strip()
    queryset = (
        Topic.objects.visible_to(user)
        .filter(
            Q(title__trgm_contains=q)
            | Q(body__trgm_contains=q)
            | Q(unit__title__trgm_contains=q)
            | Q(unit__subject__name__trgm_contains=q)
        )
        .with_stars(user)
        .select_related("unit__subject")
    )
    if by_stars:
        return queryset.order_by("-star_count", *DEFAULT_ORDER)
    return queryset.order_by(*DEFAULT_ORDER)
