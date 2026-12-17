from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    """管理者（is_staff）だけ。"""

    message = "管理者だけが使えます。"

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)
