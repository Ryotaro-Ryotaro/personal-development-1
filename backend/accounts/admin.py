from django import forms
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm as BaseUserChangeForm

from .models import User, normalize_email
from .services import delete_account, send_invitation


class UserCreationForm(forms.ModelForm):
    """管理画面でのユーザーの作成。パスワードは入れず、招待メールで本人が設定する。"""

    class Meta:
        model = User
        fields = ("email", "display_name")

    def clean_email(self):
        email = normalize_email(self.cleaned_data["email"])
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("このメールアドレスのユーザーはすでにいます。")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_unusable_password()
        if commit:
            user.save()
        return user


class UserChangeForm(BaseUserChangeForm):
    class Meta:
        model = User
        fields = "__all__"


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    form = UserChangeForm
    add_form = UserCreationForm

    list_display = ("email", "display_name", "is_staff", "is_active", "created_at")
    list_filter = ("is_staff", "is_active")
    search_fields = ("email", "display_name")
    ordering = ("email",)
    readonly_fields = ("last_login", "last_home_seen_at", "created_at", "updated_at")

    fieldsets = (
        (None, {"fields": ("email", "display_name", "password")}),
        ("権限", {"fields": ("is_active", "is_staff", "is_superuser")}),
        ("記録", {"fields": ("last_login", "last_home_seen_at", "created_at", "updated_at")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "display_name")}),)
    filter_horizontal = ()
    actions = ["send_invitation_email"]

    # 管理画面からの削除も、本人の削除と同じ処理（スターやコメントの後始末）を通す
    def delete_model(self, request, obj):
        delete_account(obj)

    def delete_queryset(self, request, queryset):
        for user in queryset:
            delete_account(user)

    @admin.action(description="招待メールを送る")
    def send_invitation_email(self, request, queryset):
        sent = 0
        for user in queryset:
            if not user.is_active:
                self.message_user(
                    request, f"{user.email} は停止中なので送りませんでした。", messages.WARNING
                )
                continue
            send_invitation(user)
            sent += 1
        if sent:
            self.message_user(request, f"{sent} 人に招待メールを送りました。", messages.SUCCESS)
