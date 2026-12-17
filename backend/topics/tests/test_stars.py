import pytest

from accounts.services import delete_account
from accounts.tests.factories import UserFactory
from catalog.tests.factories import UnitFactory
from topics.models import Star
from topics.tests.factories import TopicFactory


def star_url(topic):
    return f"/api/v1/topics/{topic.pk}/star/"


def give_stars(topic, count):
    for user in UserFactory.create_batch(count):
        Star.objects.create(user=user, topic=topic)


@pytest.mark.django_db
class TestStarApi:
    def test_anonymous_cannot_star(self, api_client):
        topic = TopicFactory()

        assert api_client.put(star_url(topic)).status_code == 401
        assert api_client.get("/api/v1/stars/").status_code == 401

    def test_put_and_delete_are_idempotent(self, auth_client, user):
        topic = TopicFactory()
        client = auth_client(user)

        first = client.put(star_url(topic)).json()
        second = client.put(star_url(topic)).json()

        assert first == second == {"starred": True, "star_count": 1}
        assert client.delete(star_url(topic)).json() == {"starred": False, "star_count": 0}
        assert client.delete(star_url(topic)).json() == {"starred": False, "star_count": 0}

    def test_draft_cannot_be_starred(self, auth_client, user):
        draft = TopicFactory(draft=True)

        assert auth_client(user).put(star_url(draft)).status_code == 404
        assert not Star.objects.exists()


@pytest.mark.django_db
class TestPrivacy:
    def test_others_stars_are_counted_but_not_revealed(self, auth_client, user, other_user):
        topic = TopicFactory()
        Star.objects.create(user=other_user, topic=topic)

        detail = auth_client(user).get(f"/api/v1/topics/{topic.pk}/").json()
        unit = auth_client(user).get(f"/api/v1/units/{topic.unit.pk}/").json()

        assert detail["star_count"] == 1
        assert detail["starred"] is False
        assert unit["topics"][0]["star_count"] == 1
        assert unit["topics"][0]["starred"] is False
        # 誰が付けたかが分かる情報は応答に入っていない
        assert str(other_user.pk) not in str(detail.get("star_count"))
        assert "stars" not in detail and "users" not in detail

    def test_star_list_contains_only_own_stars(self, auth_client, user, other_user):
        mine = TopicFactory(title="自分の")
        others = TopicFactory(title="他人の")
        Star.objects.create(user=user, topic=mine)
        Star.objects.create(user=other_user, topic=others)
        Star.objects.create(user=other_user, topic=mine)

        data = auth_client(user).get("/api/v1/stars/").json()

        assert [t["title"] for t in data["results"]] == ["自分の"]
        assert data["results"][0]["star_count"] == 2
        assert data["results"][0]["starred"] is True

    def test_star_list_hides_topics_that_became_drafts(self, auth_client, user):
        topic = TopicFactory()
        Star.objects.create(user=user, topic=topic)
        topic.status = "draft"
        topic.save()

        assert auth_client(user).get("/api/v1/stars/").json()["count"] == 0


@pytest.mark.django_db
class TestOrdering:
    def test_unit_topics_by_number_or_by_stars(self, auth_client, user):
        unit = UnitFactory()
        first = TopicFactory(unit=unit, order=1, title="1 番")
        second = TopicFactory(unit=unit, order=2, title="2 番")
        third = TopicFactory(unit=unit, order=3, title="3 番")
        give_stars(third, 2)
        give_stars(second, 2)
        give_stars(first, 1)
        client = auth_client(user)

        default = client.get(f"/api/v1/units/{unit.pk}/").json()["topics"]
        by_stars = client.get(f"/api/v1/units/{unit.pk}/?ordering=stars").json()["topics"]

        assert [t["title"] for t in default] == ["1 番", "2 番", "3 番"]
        # 同じ数なら番号順
        assert [t["title"] for t in by_stars] == ["2 番", "3 番", "1 番"]

    def test_star_list_newest_first_or_by_stars(self, auth_client, user):
        old = TopicFactory(title="先に付けた")
        new = TopicFactory(title="後に付けた")
        client = auth_client(user)
        client.put(star_url(old))
        client.put(star_url(new))
        give_stars(old, 3)

        default = client.get("/api/v1/stars/").json()["results"]
        by_stars = client.get("/api/v1/stars/?ordering=stars").json()["results"]

        assert [t["title"] for t in default] == ["後に付けた", "先に付けた"]
        assert [t["title"] for t in by_stars] == ["先に付けた", "後に付けた"]
        assert default[0]["subject"]["id"] == new.unit.subject.pk

    def test_star_list_is_paginated_by_20(self, auth_client, user):
        for topic in TopicFactory.create_batch(21):
            Star.objects.create(user=user, topic=topic)

        data = auth_client(user).get("/api/v1/stars/").json()

        assert data["count"] == 21
        assert len(data["results"]) == 20


@pytest.mark.django_db
class TestAccountDeletion:
    def test_deleting_account_removes_stars_and_lowers_count(self, auth_client, user, other_user):
        topic = TopicFactory()
        Star.objects.create(user=user, topic=topic)
        Star.objects.create(user=other_user, topic=topic)

        delete_account(user)

        assert not Star.objects.filter(user_id=user.pk).exists()
        detail = auth_client(other_user).get(f"/api/v1/topics/{topic.pk}/").json()
        assert detail["star_count"] == 1
