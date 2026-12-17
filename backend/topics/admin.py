from django.contrib import admin

from .models import CheckQuestion, Topic


class ReadOnlyAdminMixin:
    """テーマの作成と編集はアプリの編集画面で行う（プレビューと数式の検査があるため）。
    管理画面では見るだけにする。"""

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class CheckQuestionInline(ReadOnlyAdminMixin, admin.StackedInline):
    model = CheckQuestion
    fields = ("order", "question", "answer")
    extra = 0


@admin.register(Topic)
class TopicAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ("title", "unit", "order", "status", "content_updated_at")
    list_filter = ("status", "unit__subject")
    search_fields = ("title",)
    list_select_related = ("unit__subject",)
    inlines = [CheckQuestionInline]
