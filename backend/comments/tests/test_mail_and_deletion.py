import pytest
from django.core import mail

from accounts.services import delete_account
from accounts.tests.factories import StaffUserFactory, UserFactory
from comments.models import Comment
from comments.tests.factories import CommentFactory, ReplyFactory
from topics.tests.factories import TopicFactory


def post(client, topic, body, parent=None, **extra):
    data = {"body": body}
    if parent:
        data["parent"] = parent.pk
    return client.post(f"/api/v1/topics/{topic.pk}/comments/", data, format="json")


@pytest.mark.django_db
class TestMail:
    def test_admins_get_mail_after_commit(
        self, auth_client, user, django_capture_on_commit_callbacks
    ):
        admins = StaffUserFactory.create_batch(2)
        StaffUserFactory(is_active=False)
        topic = TopicFactory(title="一次方程式")

        with django_capture_on_commit_callbacks(execute=True):
            post(auth_client(user), topic, "誤植では？" + "あ" * 300)

        assert sorted(m.to[0] for m in mail.outbox) == sorted(a.email for a in admins)
        message = mail.outbox[0]
        assert len(message.to) == 1
        assert "一次方程式" in message.subject
        assert user.display_name in message.body
        assert "誤植では？" in message.body
        assert "あ" * 300 not in message.body
        assert f"http://localhost:5173/topics/{topic.pk}" in message.body

    def test_mail_is_plain_text_without_html_escaping(
        self, auth_client, user, django_capture_on_commit_callbacks
    ):
        StaffUserFactory()

        with django_capture_on_commit_callbacks(execute=True):
            post(auth_client(user), TopicFactory(), "a < b & c")

        assert "a < b & c" in mail.outbox[0].body

    def test_reply_mail_says_reply(self, auth_client, user, django_capture_on_commit_callbacks):
        StaffUserFactory()
        comment = CommentFactory()

        with django_capture_on_commit_callbacks(execute=True):
            post(auth_client(user), comment.topic, "返信です", parent=comment)

        assert "返信" in mail.outbox[0].subject

    def test_admin_does_not_get_mail_for_own_comment(
        self, auth_client, staff_user, django_capture_on_commit_callbacks
    ):
        other_admin = StaffUserFactory()

        with django_capture_on_commit_callbacks(execute=True):
            post(auth_client(staff_user), TopicFactory(), "管理者のコメント")

        assert [m.to[0] for m in mail.outbox] == [other_admin.email]

    def test_mail_is_not_sent_before_commit(
        self, auth_client, user, django_capture_on_commit_callbacks
    ):
        StaffUserFactory()

        with django_capture_on_commit_callbacks(execute=False) as callbacks:
            post(auth_client(user), TopicFactory(), "まだ送らない")

        assert mail.outbox == []
        assert len(callbacks) == 1

    def test_posting_succeeds_even_if_mail_fails(
        self, auth_client, user, monkeypatch, django_capture_on_commit_callbacks
    ):
        StaffUserFactory()

        def broken(*args, **kwargs):
            raise ConnectionError("SMTP が止まっている")

        monkeypatch.setattr("comments.services.send_templated_email", broken)
        with django_capture_on_commit_callbacks(execute=True):
            response = post(auth_client(user), TopicFactory(), "それでも保存される")

        assert response.status_code == 201
        assert Comment.objects.filter(body="それでも保存される").exists()


@pytest.mark.django_db
class TestAccountDeletion:
    """requirements.md 3-6 の表のとおりにコメントが片付くこと。"""

    def test_comment_without_replies_is_removed(self, user):
        comment = CommentFactory(author=user)

        delete_account(user)

        assert not Comment.objects.filter(pk=comment.pk).exists()

    def test_comment_with_others_replies_stays_as_deleted(self, user, other_user):
        comment = CommentFactory(author=user, body="消える本文")
        reply = ReplyFactory(parent=comment, author=other_user)

        delete_account(user)

        comment.refresh_from_db()
        assert comment.is_deleted and comment.body == "" and comment.author is None
        assert Comment.objects.filter(pk=reply.pk, author=other_user).exists()

    def test_own_replies_are_removed(self, user, other_user):
        comment = CommentFactory(author=other_user)
        reply = ReplyFactory(parent=comment, author=user)

        delete_account(user)

        assert not Comment.objects.filter(pk=reply.pk).exists()
        assert Comment.objects.filter(pk=comment.pk, is_deleted=False).exists()

    def test_comment_with_only_own_replies_is_removed_entirely(self, user):
        comment = CommentFactory(author=user)
        ReplyFactory(parent=comment, author=user)

        delete_account(user)

        assert not Comment.objects.exists()

    def test_deleted_comment_goes_away_when_users_last_reply_is_removed(self, user):
        someone = UserFactory()
        comment = CommentFactory(author=someone)
        ReplyFactory(parent=comment, author=user)
        delete_account(someone)
        comment.refresh_from_db()
        assert comment.is_deleted

        delete_account(user)

        assert not Comment.objects.exists()

    def test_other_users_comments_are_untouched(self, user, other_user):
        mine = CommentFactory(author=user)
        theirs = CommentFactory(author=other_user, topic=mine.topic)

        delete_account(user)

        theirs.refresh_from_db()
        assert theirs.body and not theirs.is_deleted
