from django.contrib import admin

from core.admin import ReadOnlyAdminMixin

from .models import CheckQuestion, Topic


class CheckQuestionInline(ReadOnlyAdminMixin, admin.StackedInline):
    model = CheckQuestion
    fields = ("order", "question", "answer")
    extra = 0


@admin.register(Topic)
class TopicAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    """テーマの作成と編集はアプリの編集画面で行う（プレビューと数式の検査があるため）。"""

    list_display = ("title", "unit", "order", "status", "content_updated_at")
    list_filter = ("status", "unit__subject")
    search_fields = ("title",)
    list_select_related = ("unit__subject",)
    inlines = [CheckQuestionInline]
