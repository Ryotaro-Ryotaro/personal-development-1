import pytest

from catalog.tests.factories import UnitFactory
from topics.models import CheckQuestion, Topic
from topics.tests.factories import CheckQuestionFactory, TopicFactory

LIST = "/api/v1/editor/topics/"


def detail(topic):
    return f"/api/v1/editor/topics/{topic.pk}/"


def payload(unit, **overrides):
    data = {
        "unit": unit.pk,
        "title": "一次方程式",
        "order": 1,
        "body": "## 考え方\n\n$ax + b = 0$",
        "status": "draft",
        "questions": [
            {"question": "$3x = 6$ を解け。", "answer": "$x = 2$"},
            {"question": "$x + 1 = 0$ を解け。", "answer": "$x = -1$"},
        ],
    }
    data.update(overrides)
    return data


def put(client, topic, **overrides):
    current = client.get(detail(topic)).json()
    data = {
        "unit": current["unit"]["id"],
        "title": current["title"],
        "order": current["order"],
        "body": current["body"],
        "status": current["status"],
        "questions": [
            {"question": q["question"], "answer": q["answer"]} for q in current["questions"]
        ],
    }
    data.update(overrides)
    return client.put(detail(topic), data, format="json")


@pytest.mark.django_db
class TestPermissions:
    def test_anonymous_gets_401(self, api_client):
        topic = TopicFactory()

        assert api_client.get(LIST).status_code == 401
        assert api_client.get(detail(topic)).status_code == 401

    def test_non_admin_gets_403_on_every_editor_api(self, auth_client, user):
        topic = TopicFactory()
        client = auth_client(user)
        unit = UnitFactory()

        assert client.get(LIST).status_code == 403
        assert client.post(LIST, payload(unit), format="json").status_code == 403
        assert client.get(detail(topic)).status_code == 403
        assert client.put(detail(topic), payload(unit), format="json").status_code == 403
        assert client.delete(detail(topic)).status_code == 403
        topic.refresh_from_db()
        assert Topic.objects.count() == 1


@pytest.mark.django_db
class TestCreate:
    def test_create_draft_has_no_dates(self, auth_client, staff_user):
        unit = UnitFactory()

        response = auth_client(staff_user).post(LIST, payload(unit), format="json")

        assert response.status_code == 201
        topic = Topic.objects.get()
        assert topic.status == "draft"
        assert topic.published_at is None and topic.content_updated_at is None
        assert topic.created_by == staff_user
        assert list(topic.questions.values_list("order", "answer")) == [
            (1, "$x = 2$"),
            (2, "$x = -1$"),
        ]
        assert response.json()["questions"][0]["question"] == "$3x = 6$ を解け。"

    def test_create_published_sets_both_dates(self, auth_client, staff_user):
        response = auth_client(staff_user).post(
            LIST, payload(UnitFactory(), status="published"), format="json"
        )

        topic = Topic.objects.get(pk=response.json()["id"])
        assert topic.published_at is not None
        assert topic.content_updated_at == topic.published_at

    @pytest.mark.parametrize(
        "field", [{"title": ""}, {"status": "secret"}, {"unit": 999999}, {"order": -1}]
    )
    def test_invalid_input_is_400(self, auth_client, staff_user, field):
        data = {**payload(UnitFactory()), **field}

        response = auth_client(staff_user).post(LIST, data, format="json")

        assert response.status_code == 400

    def test_empty_question_is_400(self, auth_client, staff_user):
        response = auth_client(staff_user).post(
            LIST,
            payload(UnitFactory(), questions=[{"question": " ", "answer": "a"}]),
            format="json",
        )

        assert response.status_code == 400

    def test_needs_check_mark_blocks_publishing_but_not_draft(self, auth_client, staff_user):
        client = auth_client(staff_user)
        body = "本文【要確認: 式】"

        draft = client.post(LIST, payload(UnitFactory(), body=body), format="json")
        published = client.post(
            LIST, payload(UnitFactory(), body=body, status="published"), format="json"
        )

        assert draft.status_code == 201
        assert published.status_code == 400
        assert published.json()["code"] == "needs_check"

    def test_figure_name_blocks_publishing_but_not_draft(self, auth_client, staff_user):
        client = auth_client(staff_user)
        body = "![グラフ](image:u1t1-fig1)"

        draft = client.post(LIST, payload(UnitFactory(), body=body), format="json")
        published = client.post(
            LIST, payload(UnitFactory(), body=body, status="published"), format="json"
        )
        numbered = client.post(
            LIST,
            payload(UnitFactory(), body="![グラフ](image:12)", status="published"),
            format="json",
        )

        assert draft.status_code == 201
        assert published.status_code == 400
        assert published.json()["code"] == "unresolved_figure"
        assert numbered.status_code == 201


@pytest.mark.django_db
class TestDatesOnUpdate:
    """requirements.md 5 章の表のとおりに日時が付くこと。"""

    def test_draft_edits_keep_dates_empty(self, auth_client, staff_user):
        topic = TopicFactory(draft=True)

        put(auth_client(staff_user), topic, body="変えた")

        topic.refresh_from_db()
        assert topic.published_at is None and topic.content_updated_at is None

    def test_first_publish_sets_both(self, auth_client, staff_user):
        topic = TopicFactory(draft=True)

        put(auth_client(staff_user), topic, status="published")

        topic.refresh_from_db()
        assert topic.published_at is not None
        assert topic.content_updated_at == topic.published_at

    @pytest.mark.parametrize(
        "change",
        [
            {"title": "新しいタイトル"},
            {"body": "誤植を直した"},
            {"questions": [{"question": "新しい問題", "answer": "答え"}]},
        ],
    )
    def test_content_change_updates_content_updated_at_only(self, auth_client, staff_user, change):
        topic = TopicFactory()
        CheckQuestionFactory(topic=topic)
        published_at, updated_at = topic.published_at, topic.content_updated_at

        put(auth_client(staff_user), topic, **change)

        topic.refresh_from_db()
        assert topic.published_at == published_at
        assert topic.content_updated_at > updated_at

    def test_reordering_questions_is_a_content_change(self, auth_client, staff_user):
        topic = TopicFactory()
        CheckQuestionFactory(topic=topic, order=1, question="A")
        CheckQuestionFactory(topic=topic, order=2, question="B")
        before = topic.content_updated_at
        client = auth_client(staff_user)
        questions = client.get(detail(topic)).json()["questions"]

        put(
            client,
            topic,
            questions=[
                {"question": q["question"], "answer": q["answer"]} for q in reversed(questions)
            ],
        )

        topic.refresh_from_db()
        assert topic.content_updated_at > before
        assert list(topic.questions.values_list("question", flat=True)) == ["B", "A"]

    @pytest.mark.parametrize("change", [{"order": 99}, {"status": "draft"}])
    def test_order_or_status_only_does_not_update(self, auth_client, staff_user, change):
        topic = TopicFactory()
        before = topic.content_updated_at

        put(auth_client(staff_user), topic, **change)

        topic.refresh_from_db()
        assert topic.content_updated_at == before

    def test_unit_change_only_does_not_update(self, auth_client, staff_user):
        topic = TopicFactory()
        before = topic.content_updated_at

        put(auth_client(staff_user), topic, unit=UnitFactory().pk)

        topic.refresh_from_db()
        assert topic.content_updated_at == before

    def test_edits_while_back_in_draft_still_update(self, auth_client, staff_user):
        topic = TopicFactory()
        published_at, before = topic.published_at, topic.content_updated_at
        client = auth_client(staff_user)
        put(client, topic, status="draft")

        put(client, topic, body="下書きの間に直した")
        put(client, topic, status="published")

        topic.refresh_from_db()
        assert topic.published_at == published_at
        assert topic.content_updated_at > before

    def test_unchanged_save_keeps_question_ids(self, auth_client, staff_user):
        topic = TopicFactory()
        question = CheckQuestionFactory(topic=topic)

        put(auth_client(staff_user), topic)

        assert CheckQuestion.objects.filter(pk=question.pk).exists()


@pytest.mark.django_db
class TestListAndDelete:
    def test_list_includes_drafts_and_filters_by_status(self, auth_client, staff_user):
        TopicFactory(title="公開")
        TopicFactory(title="下書き", draft=True)
        client = auth_client(staff_user)

        everything = client.get(LIST).json()
        drafts = client.get(f"{LIST}?status=draft").json()

        assert everything["count"] == 2
        assert [t["title"] for t in drafts["results"]] == ["下書き"]

    def test_list_is_paginated_by_20(self, auth_client, staff_user):
        TopicFactory.create_batch(21)

        data = auth_client(staff_user).get(LIST).json()

        assert data["count"] == 21
        assert len(data["results"]) == 20
        assert data["next"]

    def test_get_draft_for_editing(self, auth_client, staff_user):
        topic = TopicFactory(draft=True)

        data = auth_client(staff_user).get(detail(topic)).json()

        assert data["status"] == "draft"
        assert data["unit"]["id"] == topic.unit.pk

    def test_delete(self, auth_client, staff_user):
        question = CheckQuestionFactory()

        response = auth_client(staff_user).delete(detail(question.topic))

        assert response.status_code == 204
        assert not Topic.objects.exists()
        assert not CheckQuestion.objects.exists()
