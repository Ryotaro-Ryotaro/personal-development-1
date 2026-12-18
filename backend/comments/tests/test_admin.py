import pytest

from accounts.models import User
from comments.models import Comment
from comments.tests.factories import CommentFactory, ReplyFactory


@pytest.fixture
def admin_client(client, db):
    admin = User.objects.create_superuser("admin@example.com", "管理者", "secret-pass-123")
    client.force_login(admin)
    return client


@pytest.mark.django_db
class TestCommentAdminIsReadOnly:
    def test_admin_can_list_and_view_comments(self, admin_client):
        comment = CommentFactory(body="誤植では？")

        assert admin_client.get("/admin/comments/comment/").status_code == 200
        response = admin_client.get(f"/admin/comments/comment/{comment.pk}/change/")
        assert response.status_code == 200
        assert "誤植では？" in response.content.decode()

    def test_admin_cannot_add_comment(self, admin_client):
        assert admin_client.get("/admin/comments/comment/add/").status_code == 403

    def test_admin_cannot_change_comment(self, admin_client):
        comment = CommentFactory(body="元の本文")

        response = admin_client.post(
            f"/admin/comments/comment/{comment.pk}/change/", {"body": "書き換え"}
        )

        assert response.status_code == 403
        comment.refresh_from_db()
        assert comment.body == "元の本文"

    def test_admin_cannot_delete_comment_with_replies(self, admin_client):
        comment = CommentFactory()
        reply = ReplyFactory(parent=comment)

        response = admin_client.post(
            f"/admin/comments/comment/{comment.pk}/delete/", {"post": "yes"}
        )

        assert response.status_code == 403
        assert Comment.objects.filter(pk__in=[comment.pk, reply.pk]).count() == 2

    def test_bulk_delete_action_is_not_available(self, admin_client):
        comments = CommentFactory.create_batch(2)

        response = admin_client.get("/admin/comments/comment/")
        admin_client.post(
            "/admin/comments/comment/",
            {
                "action": "delete_selected",
                "_selected_action": [c.pk for c in comments],
                "post": "yes",
            },
        )

        assert "delete_selected" not in response.content.decode()
        assert Comment.objects.count() == 2
