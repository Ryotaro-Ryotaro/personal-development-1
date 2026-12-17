import pytest

from catalog.tests.factories import UnitFactory
from topics.tests.factories import CheckQuestionFactory, TopicFactory


@pytest.mark.django_db
class TestAnonymous:
    def test_unit_and_topic_need_login(self, api_client):
        topic = TopicFactory()

        assert api_client.get(f"/api/v1/units/{topic.unit.pk}/").status_code == 401
        assert api_client.get(f"/api/v1/topics/{topic.pk}/").status_code == 401


@pytest.mark.django_db
class TestUnitDetail:
    def test_lists_published_topics_in_order_with_breadcrumb(self, auth_client, user):
        unit = UnitFactory(title="方程式")
        TopicFactory(unit=unit, title="二次", order=2)
        TopicFactory(unit=unit, title="一次", order=1)
        TopicFactory(unit=unit, title="下書き", order=3, draft=True)

        data = auth_client(user).get(f"/api/v1/units/{unit.pk}/").json()

        assert data["title"] == "方程式"
        assert data["subject"] == {"id": unit.subject.pk, "name": unit.subject.name}
        assert [t["title"] for t in data["topics"]] == ["一次", "二次"]

    def test_staff_also_sees_drafts(self, auth_client, staff_user):
        unit = UnitFactory()
        TopicFactory(unit=unit, order=1)
        TopicFactory(unit=unit, order=2, draft=True)

        data = auth_client(staff_user).get(f"/api/v1/units/{unit.pk}/").json()

        assert [t["status"] for t in data["topics"]] == ["published", "draft"]


@pytest.mark.django_db
class TestTopicDetail:
    def test_returns_body_questions_and_breadcrumb(self, auth_client, user):
        topic = TopicFactory(title="一次方程式")
        CheckQuestionFactory(topic=topic, order=2, question="2 問目")
        CheckQuestionFactory(topic=topic, order=1, question="1 問目")

        data = auth_client(user).get(f"/api/v1/topics/{topic.pk}/").json()

        assert data["title"] == "一次方程式"
        assert data["body"] == topic.body
        assert data["unit"] == {"id": topic.unit.pk, "title": topic.unit.title}
        assert data["subject"]["id"] == topic.unit.subject.pk
        assert [q["question"] for q in data["questions"]] == ["1 問目", "2 問目"]
        assert data["content_updated_at"] is not None

    def test_draft_is_404_for_users_even_by_id(self, auth_client, user):
        draft = TopicFactory(draft=True)

        assert auth_client(user).get(f"/api/v1/topics/{draft.pk}/").status_code == 404

    def test_staff_can_see_draft(self, auth_client, staff_user):
        draft = TopicFactory(draft=True)

        response = auth_client(staff_user).get(f"/api/v1/topics/{draft.pk}/")

        assert response.status_code == 200
        assert response.json()["status"] == "draft"
