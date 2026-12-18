class ReadOnlyAdminMixin:
    """管理画面では見るだけにする（追加・変更・削除をさせない）。

    決まりのある操作（テーマの保存、コメントの削除など）は、アプリの画面とサービス関数だけで行うため。
    """

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
