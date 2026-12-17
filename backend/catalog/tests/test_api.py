import pytest

from catalog.tests.factories import FieldFactory, SubjectFactory, UnitFactory
from topics.tests.factories import TopicFactory


@pytest.mark.django_db
class TestAnonymous:
    @pytest.mark.parametrize("path", ["/api/v1/fields/", "/api/v1/subjects/"])
    def test_lists_need_login(self, api_client, path):
        assert api_client.get(path).status_code == 401

    def test_detail_needs_login(self, api_client):
        subject = SubjectFactory()

        assert api_client.get(f"/api/v1/subjects/{subject.pk}/").status_code == 401


@pytest.mark.django_db
class TestReadOnly:
    @pytest.mark.parametrize("method", ["post", "put", "patch", "delete"])
    def test_catalog_cannot_be_written_through_api(self, auth_client, staff_user, method):
        subject = SubjectFactory()
        client = auth_client(staff_user)
        data = {"name": "変更", "title": "変更"}

        for path in [
            "/api/v1/fields/",
            "/api/v1/subjects/",
            f"/api/v1/subjects/{subject.pk}/",
            f"/api/v1/units/{UnitFactory(subject=subject).pk}/",
        ]:
            response = getattr(client, method)(path, data, format="json")
            assert response.status_code == 405, (method, path)


@pytest.mark.django_db
class TestSubjectList:
    def test_lists_subjects_with_units_in_order(self, auth_client, user):
        math = FieldFactory(name="数学")
        senmon = FieldFactory(name="専門")
        linear = SubjectFactory(name="線形代数学", name_kana="せんけい", field=math)
        SubjectFactory(name="電気回路", name_kana="でんきかいろ", field=senmon)
        SubjectFactory(name="電磁気学", name_kana="でんじき", year_level=2, field=math)
        UnitFactory(subject=linear, title="行列", order=2)
        UnitFactory(subject=linear, title="方程式", order=1)

        data = auth_client(user).get("/api/v1/subjects/").json()

        assert [s["name"] for s in data] == ["電気回路", "線形代数学", "電磁気学"]
        linear_data = data[1]
        assert linear_data["field"] == {"id": math.pk, "name": "数学"}
        assert linear_data["term_label"] == "後期"
        assert [u["title"] for u in linear_data["units"]] == ["方程式", "行列"]

    def test_filter_by_year_and_field(self, auth_client, user):
        math = FieldFactory()
        SubjectFactory(name="A", year_level=1, field=math)
        SubjectFactory(name="B", year_level=2, field=math)
        SubjectFactory(name="C", year_level=1)
        client = auth_client(user)

        by_year = client.get("/api/v1/subjects/?year_level=1").json()
        by_field = client.get(f"/api/v1/subjects/?field={math.pk}").json()
        both = client.get(f"/api/v1/subjects/?year_level=2&field={math.pk}").json()

        assert sorted(s["name"] for s in by_year) == ["A", "C"]
        assert sorted(s["name"] for s in by_field) == ["A", "B"]
        assert [s["name"] for s in both] == ["B"]

    @pytest.mark.parametrize("query", ["year_level=9", "year_level=x", "field=-1"])
    def test_bad_filter_is_400(self, auth_client, user, query):
        assert auth_client(user).get(f"/api/v1/subjects/?{query}").status_code == 400

    def test_field_list(self, auth_client, user):
        FieldFactory(name="古い")
        FieldFactory(name="新しい")

        data = auth_client(user).get("/api/v1/fields/").json()

        assert [f["name"] for f in data] == ["新しい", "古い"]


@pytest.mark.django_db
class TestSubjectDetail:
    def test_topic_count_hides_drafts_from_users(self, auth_client, user, staff_user):
        unit = UnitFactory()
        TopicFactory(unit=unit)
        TopicFactory(unit=unit, draft=True)
        path = f"/api/v1/subjects/{unit.subject.pk}/"

        as_user = auth_client(user).get(path).json()
        as_staff = auth_client(staff_user).get(path).json()

        assert as_user["units"][0]["topic_count"] == 1
        assert as_staff["units"][0]["topic_count"] == 2

    def test_unknown_subject_is_404(self, auth_client, user):
        assert auth_client(user).get("/api/v1/subjects/999999/").status_code == 404
