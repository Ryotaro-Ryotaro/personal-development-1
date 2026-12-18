from django.contrib import admin

from core.admin import ReadOnlyAdminMixin

from .models import Comment


@admin.register(Comment)
class CommentAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    """コメントは見るだけ。

    管理画面から消すと delete_comment() を通らず、返信ごと消えてしまう（「削除されたコメント」として
    残す決まりを守れない）。削除はアプリのテーマのページから行う。
    """

    list_display = ("id", "topic", "author", "parent", "is_deleted", "created_at")
    list_filter = ("is_deleted",)
    search_fields = ("body",)
    list_select_related = ("topic", "author")
    fields = ("topic", "author", "parent", "body", "is_deleted", "edited_at", "created_at")
