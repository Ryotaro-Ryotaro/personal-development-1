from django.contrib import admin

from .models import Field, Subject, Unit


@admin.register(Field)
class FieldAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at")
    search_fields = ("name",)


class UnitInline(admin.TabularInline):
    model = Unit
    fields = ("order", "title")
    extra = 1


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("name", "name_kana", "year_level", "term", "field")
    list_filter = ("year_level", "term", "field")
    search_fields = ("name", "name_kana")
    inlines = [UnitInline]


@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ("title", "subject", "order")
    list_filter = ("subject__year_level", "subject")
    search_fields = ("title", "subject__name")
    list_select_related = ("subject",)
