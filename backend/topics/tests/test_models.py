import pytest
from django.contrib.auth.models import AnonymousUser
from django.db.models import ProtectedError

from accounts.services import delete_account
from catalog.tests.factories import UnitFactory
from topics.models import Topic
from topics.tests.factories import CheckQuestionFactory, TopicFactory


@pytest.mark.django_db
class TestTopic:
    def test_topics_follow_order_number(self):
        unit = UnitFactory()
        TopicFactory(unit=unit, title="B", order=2)
        TopicFactory(unit=unit, title="A", order=1)

        assert list(unit.topics.values_list("title", flat=True)) == ["A", "B"]

    def test_new_topic_is_draft_without_dates(self):
        topic = Topic.objects.create(unit=UnitFactory(), title="新しいテーマ")

        assert topic.status == Topic.Status.DRAFT
        assert topic.published_at is None
        assert topic.content_updated_at is None

    def test_unit_with_topics_cannot_be_deleted(self):
        topic = TopicFactory()

        with pytest.raises(ProtectedError):
            topic.unit.delete()

    def test_topic_remains_after_creator_is_deleted(self, staff_user):
        topic = TopicFactory(created_by=staff_user)

        delete_account(staff_user)

        topic.refresh_from_db()
        assert topic.created_by is None

    def test_questions_are_deleted_with_topic(self):
        question = CheckQuestionFactory()

        question.topic.delete()

        assert not type(question).objects.filter(pk=question.pk).exists()

    def test_questions_follow_order_number(self):
        topic = TopicFactory()
        CheckQuestionFactory(topic=topic, order=2, question="2 問目")
        CheckQuestionFactory(topic=topic, order=1, question="1 問目")

        assert list(topic.questions.values_list("question", flat=True)) == ["1 問目", "2 問目"]


@pytest.mark.django_db
class TestVisibility:
    def test_drafts_are_visible_only_to_staff(self, user, staff_user):
        published = TopicFactory()
        draft = TopicFactory(draft=True)

        assert list(Topic.objects.visible_to(user)) == [published]
        assert list(Topic.objects.visible_to(AnonymousUser())) == [published]
        assert set(Topic.objects.visible_to(staff_user)) == {published, draft}


@pytest.mark.django_db
class TestAdminIsReadOnly:
    def test_superuser_cannot_add_or_change_topics_in_admin(self, client):
        from accounts.models import User

        admin = User.objects.create_superuser("admin@example.com", "管理者", "secret-pass-123")
        client.force_login(admin)
        topic = TopicFactory()

        assert client.get("/admin/topics/topic/").status_code == 200
        assert client.get("/admin/topics/topic/add/").status_code == 403
        response = client.post(f"/admin/topics/topic/{topic.pk}/change/", {"title": "変更"})
        topic.refresh_from_db()
        assert response.status_code == 403
        assert topic.title != "変更"
