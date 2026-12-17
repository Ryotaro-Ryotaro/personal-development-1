import pytest
from django.core.exceptions import ValidationError
from django.db.models import ProtectedError

from catalog.models import Subject, Unit
from catalog.tests.factories import FieldFactory, SubjectFactory, UnitFactory


@pytest.mark.django_db
class TestSubjectOrdering:
    def test_year_then_newer_field_then_kana(self):
        older_field = FieldFactory(name="数学")
        newer_field = FieldFactory(name="専門")
        subjects = [
            SubjectFactory(
                name="電磁気学", name_kana="でんじきがく", year_level=2, field=newer_field
            ),
            SubjectFactory(name="線形代数学", name_kana="せんけいだいすうがく", field=older_field),
            SubjectFactory(name="微分積分学", name_kana="びぶんせきぶんがく", field=older_field),
            SubjectFactory(name="電気回路", name_kana="でんきかいろ", field=newer_field),
            SubjectFactory(name="回路演習", name_kana="かいろえんしゅう", field=newer_field),
        ]

        names = list(Subject.objects.values_list("name", flat=True))

        assert names == ["回路演習", "電気回路", "線形代数学", "微分積分学", "電磁気学"]
        assert len(names) == len(subjects)


@pytest.mark.django_db
class TestUnitOrdering:
    def test_units_follow_order_number(self):
        subject = SubjectFactory()
        UnitFactory(subject=subject, title="2 章", order=2)
        UnitFactory(subject=subject, title="1 章", order=1)
        UnitFactory(subject=subject, title="3 章", order=3)

        assert list(subject.units.values_list("title", flat=True)) == ["1 章", "2 章", "3 章"]
        assert list(Unit.objects.values_list("title", flat=True)) == ["1 章", "2 章", "3 章"]


@pytest.mark.django_db
class TestProtect:
    def test_field_with_subjects_cannot_be_deleted(self):
        subject = SubjectFactory()

        with pytest.raises(ProtectedError):
            subject.field.delete()

    def test_subject_with_units_cannot_be_deleted(self):
        unit = UnitFactory()

        with pytest.raises(ProtectedError):
            unit.subject.delete()

    def test_empty_field_can_be_deleted(self):
        field = FieldFactory()

        field.delete()


@pytest.mark.django_db
class TestValidation:
    @pytest.mark.parametrize("kana", ["せんけいだいすうがく", "でんきかいろ1", "えーあい"])
    def test_valid_kana(self, kana):
        SubjectFactory.build(name_kana=kana, field=FieldFactory()).full_clean()

    @pytest.mark.parametrize("kana", ["線形代数学", "センケイ", ""])
    def test_invalid_kana(self, kana):
        with pytest.raises(ValidationError):
            SubjectFactory.build(name_kana=kana, field=FieldFactory()).full_clean()

    @pytest.mark.parametrize("year", [0, 5])
    def test_year_level_is_1_to_4(self, year):
        with pytest.raises(ValidationError):
            SubjectFactory.build(year_level=year, field=FieldFactory()).full_clean()


@pytest.mark.django_db
class TestAdmin:
    @pytest.mark.parametrize(
        "path", ["/admin/catalog/field/", "/admin/catalog/subject/", "/admin/catalog/unit/"]
    )
    def test_non_staff_cannot_open_catalog_admin(self, client, user, path):
        client.force_login(user)

        response = client.get(path)

        assert response.status_code == 302
        assert "/admin/login/" in response["Location"]

    def test_superuser_can_add_subject_with_units(self, client):
        from accounts.models import User

        admin = User.objects.create_superuser("admin@example.com", "管理者", "secret-pass-123")
        client.force_login(admin)
        field = FieldFactory()

        response = client.post(
            "/admin/catalog/subject/add/",
            {
                "name": "線形代数学",
                "name_kana": "せんけいだいすうがく",
                "year_level": 1,
                "term": "second",
                "field": field.pk,
                "units-TOTAL_FORMS": 1,
                "units-INITIAL_FORMS": 0,
                "units-0-order": 1,
                "units-0-title": "行列",
            },
        )

        assert response.status_code == 302
        subject = Subject.objects.get(name="線形代数学")
        assert list(subject.units.values_list("title", flat=True)) == ["行列"]
