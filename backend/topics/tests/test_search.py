import pytest

from accounts.tests.factories import UserFactory
from catalog.tests.factories import FieldFactory, SubjectFactory, UnitFactory
from topics.models import Star
from topics.tests.factories import TopicFactory

SEARCH = "/api/v1/search/"


def titles(response):
    return [t["title"] for t in response.json()["results"]]


@pytest.mark.django_db
class TestSearch:
    def test_anonymous_gets_401(self, api_client):
        assert api_client.get(f"{SEARCH}?q=行列").status_code == 401

    @pytest.mark.parametrize(
        ("where", "q"),
        [("subject", "代数"), ("unit", "固有"), ("title", "対角"), ("body", "ジョルダン")],
    )
    def test_partial_match_on_each_field(self, auth_client, user, where, q):
        subject = SubjectFactory(name="線形代数学")
        unit = UnitFactory(subject=subject, title="固有値と固有ベクトル")
        TopicFactory(unit=unit, title="対角化", body="ジョルダン標準形にもふれる。")
        TopicFactory(title="無関係", body="ちがう話")

        response = auth_client(user).get(SEARCH, {"q": q})

        assert response.status_code == 200
        assert titles(response) == ["対角化"], where

    def test_ascii_is_case_insensitive(self, auth_client, user):
        TopicFactory(title="RLC 回路")

        assert titles(auth_client(user).get(SEARCH, {"q": "rlc"})) == ["RLC 回路"]

    def test_percent_and_underscore_are_literal(self, auth_client, user):
        TopicFactory(title="効率 100% の話")
        TopicFactory(title="ふつうの話")

        assert titles(auth_client(user).get(SEARCH, {"q": "%"})) == ["効率 100% の話"]
        assert titles(auth_client(user).get(SEARCH, {"q": "_"})) == []

    def test_drafts_are_not_found_by_users(self, auth_client, user, staff_user):
        TopicFactory(title="下書きの行列", draft=True)

        assert titles(auth_client(user).get(SEARCH, {"q": "行列"})) == []
        assert titles(auth_client(staff_user).get(SEARCH, {"q": "行列"})) == ["下書きの行列"]

    @pytest.mark.parametrize("q", ["", "   ", "あ" * 101])
    def test_bad_query_is_400(self, auth_client, user, q):
        assert auth_client(user).get(SEARCH, {"q": q}).status_code == 400

    def test_missing_query_is_400(self, auth_client, user):
        assert auth_client(user).get(SEARCH).status_code == 400

    def test_default_order_follows_subject_unit_topic(self, auth_client, user):
        field = FieldFactory()
        year2 = SubjectFactory(name="二年の行列", name_kana="あ", year_level=2, field=field)
        year1 = SubjectFactory(name="一年の行列", name_kana="い", year_level=1, field=field)
        u2 = UnitFactory(subject=year1, order=2)
        u1 = UnitFactory(subject=year1, order=1)
        TopicFactory(unit=UnitFactory(subject=year2), title="D")
        TopicFactory(unit=u2, title="C")
        TopicFactory(unit=u1, order=2, title="B")
        TopicFactory(unit=u1, order=1, title="A")

        assert titles(auth_client(user).get(SEARCH, {"q": "行列"})) == ["A", "B", "C", "D"]

    def test_order_by_stars(self, auth_client, user):
        unit = UnitFactory(title="行列")
        TopicFactory(unit=unit, order=1, title="少ない")
        many = TopicFactory(unit=unit, order=2, title="多い")
        for fan in UserFactory.create_batch(2):
            Star.objects.create(user=fan, topic=many)

        data = auth_client(user).get(SEARCH, {"q": "行列", "ordering": "stars"}).json()

        assert [t["title"] for t in data["results"]] == ["多い", "少ない"]
        assert data["results"][0]["star_count"] == 2
        assert data["results"][0]["subject"]["id"] == unit.subject_id

    def test_results_are_paginated_by_20(self, auth_client, user):
        TopicFactory.create_batch(21, body="行列の話")

        data = auth_client(user).get(SEARCH, {"q": "行列"}).json()

        assert data["count"] == 21
        assert len(data["results"]) == 20
