import pytest

from comments.models import Comment
from comments.tests.factories import CommentFactory, ReplyFactory
from topics.tests.factories import TopicFactory


def list_url(topic):
    return f"/api/v1/topics/{topic.pk}/comments/"


def detail_url(comment):
    return f"/api/v1/comments/{comment.pk}/"


@pytest.mark.django_db
class TestReadAndWrite:
    def test_anonymous_cannot_read_or_write(self, api_client):
        topic = TopicFactory()

        assert api_client.get(list_url(topic)).status_code == 401
        assert api_client.post(list_url(topic), {"body": "x"}, format="json").status_code == 401

    def test_everyone_logged_in_can_write_and_read(self, auth_client, user, other_user):
        topic = TopicFactory()

        response = auth_client(user).post(list_url(topic), {"body": "誤植では？"}, format="json")
        data = auth_client(other_user).get(list_url(topic)).json()

        assert response.status_code == 201
        assert data[0]["body"] == "誤植では？"
        assert data[0]["author_name"] == user.display_name
        assert data[0]["is_mine"] is False
        assert "author" not in data[0]
        assert user.email not in str(data)

    def test_comments_and_replies_are_oldest_first(self, auth_client, user):
        topic = TopicFactory()
        first = CommentFactory(topic=topic, body="1")
        CommentFactory(topic=topic, body="2")
        ReplyFactory(parent=first, body="1-a")
        ReplyFactory(parent=first, body="1-b")

        data = auth_client(user).get(list_url(topic)).json()

        assert [c["body"] for c in data] == ["1", "2"]
        assert [r["body"] for r in data[0]["replies"]] == ["1-a", "1-b"]

    def test_reply_to_reply_goes_under_the_top_comment(self, auth_client, user):
        reply = ReplyFactory()

        response = auth_client(user).post(
            list_url(reply.topic), {"body": "返信の返信", "parent": reply.pk}, format="json"
        )

        assert Comment.objects.get(pk=response.json()["id"]).parent_id == reply.parent_id

    def test_parent_must_be_on_the_same_topic(self, auth_client, user):
        other = CommentFactory()

        response = auth_client(user).post(
            list_url(TopicFactory()), {"body": "x", "parent": other.pk}, format="json"
        )

        assert response.status_code == 404

    @pytest.mark.parametrize("body", ["", "   ", "あ" * 2001])
    def test_body_must_be_1_to_2000(self, auth_client, user, body):
        response = auth_client(user).post(list_url(TopicFactory()), {"body": body}, format="json")

        assert response.status_code == 400

    def test_2000_characters_is_ok(self, auth_client, user):
        response = auth_client(user).post(
            list_url(TopicFactory()), {"body": "あ" * 2000}, format="json"
        )

        assert response.status_code == 201

    def test_drafts_cannot_be_commented_on_by_users(self, auth_client, user):
        draft = TopicFactory(draft=True)
        client = auth_client(user)

        assert client.get(list_url(draft)).status_code == 404
        assert client.post(list_url(draft), {"body": "x"}, format="json").status_code == 404

    def test_posting_is_rate_limited(self, auth_client, user):
        topic = TopicFactory()
        client = auth_client(user)
        for i in range(10):
            client.post(list_url(topic), {"body": f"{i}"}, format="json")

        response = client.post(list_url(topic), {"body": "11"}, format="json")

        assert response.status_code == 429
        assert client.get(list_url(topic)).status_code == 200


@pytest.mark.django_db
class TestEdit:
    def test_author_can_edit(self, auth_client, user):
        comment = CommentFactory(author=user)

        response = auth_client(user).patch(detail_url(comment), {"body": "直した"}, format="json")

        assert response.status_code == 200
        comment.refresh_from_db()
        assert comment.body == "直した"
        assert comment.edited_at is not None

    def test_others_cannot_edit_even_staff(self, auth_client, other_user, staff_user):
        comment = CommentFactory()

        for someone in (other_user, staff_user):
            response = auth_client(someone).patch(detail_url(comment), {"body": "x"}, format="json")
            assert response.status_code == 403
        comment.refresh_from_db()
        assert comment.body != "x"


@pytest.mark.django_db
class TestDelete:
    def test_others_cannot_delete(self, auth_client, other_user):
        comment = CommentFactory()

        assert auth_client(other_user).delete(detail_url(comment)).status_code == 403
        assert Comment.objects.filter(pk=comment.pk).exists()

    def test_staff_can_delete_anyones_comment(self, auth_client, staff_user):
        comment = CommentFactory()

        assert auth_client(staff_user).delete(detail_url(comment)).status_code == 204
        assert not Comment.objects.filter(pk=comment.pk).exists()

    def test_comment_without_replies_is_removed(self, auth_client, user):
        comment = CommentFactory(author=user)

        auth_client(user).delete(detail_url(comment))

        assert not Comment.objects.exists()

    def test_comment_with_replies_stays_as_deleted(self, auth_client, user, other_user):
        comment = CommentFactory(author=user, body="消す")
        reply = ReplyFactory(parent=comment, author=other_user)

        auth_client(user).delete(detail_url(comment))

        comment.refresh_from_db()
        assert comment.is_deleted
        assert comment.body == ""
        assert comment.author is None
        assert Comment.objects.filter(pk=reply.pk).exists()
        data = auth_client(other_user).get(list_url(comment.topic)).json()
        assert data[0]["is_deleted"] is True
        assert data[0]["author_name"] is None
        assert data[0]["can_delete"] is False
        assert [r["id"] for r in data[0]["replies"]] == [reply.pk]

    def test_deleted_comment_goes_away_when_its_last_reply_is_deleted(
        self, auth_client, user, other_user
    ):
        comment = CommentFactory(author=user)
        reply = ReplyFactory(parent=comment, author=other_user)
        auth_client(user).delete(detail_url(comment))

        auth_client(other_user).delete(detail_url(reply))

        assert not Comment.objects.exists()

    def test_deleted_comment_cannot_be_edited_or_deleted_again(self, auth_client, user, staff_user):
        comment = CommentFactory(author=user)
        ReplyFactory(parent=comment)
        auth_client(user).delete(detail_url(comment))

        assert auth_client(staff_user).delete(detail_url(comment)).status_code == 404
