from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    """20 件ずつのページ分け。検索結果、スターの一覧、編集画面のテーマの一覧だけで使う。"""

    page_size = 20
