from datetime import timedelta

import pytest
from django.utils import timezone

from topics.news import MAX_ITEMS
from topics.tests.factories import TopicFactory

NEWS = "/api/v1/home/news/"


def ago(**kwargs):
    return timezone.now() - timedelta(**kwargs)


def published(days_ago, updated_days_ago=None, **kwargs):
    at = ago(days=days_ago)
    updated = ago(days=updated_days_ago) if updated_days_ago is not None else at
    return TopicFactory(published_at=at, content_updated_at=updated, **kwargs)


def kinds(response):
    return [(item["kind"], item["topic"]["title"]) for item in response.json()]


@pytest.mark.django_db
class TestNews:
    def test_anonymous_gets_401(self, api_client):
        assert api_client.get(NEWS).status_code == 401

    def test_first_visit_shows_last_two_weeks(self, auth_client, user):
        published(10, title="10 日前")
        published(20, title="20 日前")

        assert kinds(auth_client(user).get(NEWS)) == [("new", "10 日前")]

    def test_new_and_updated_since_last_visit(self, auth_client, user):
        user.last_home_seen_at = ago(days=3)
        user.save()
        published(1, title="新しい")
        published(10, updated_days_ago=2, title="直された")
        published(10, title="古い")

        response = auth_client(user).get(NEWS)

        assert kinds(response) == [("new", "新しい"), ("updated", "直された")]
        item = response.json()[0]
        assert item["topic"]["subject"]["name"]
        assert item["topic"]["unit"]["title"]

    def test_new_and_updated_at_once_is_only_new(self, auth_client, user):
        user.last_home_seen_at = ago(days=3)
        user.save()
        published(2, updated_days_ago=1, title="公開してすぐ直した")

        assert kinds(auth_client(user).get(NEWS)) == [("new", "公開してすぐ直した")]

    def test_drafts_are_never_shown_even_to_staff(self, auth_client, staff_user):
        TopicFactory(draft=True, title="下書き")
        published(1, status="draft", title="下書きに戻した")

        assert kinds(auth_client(staff_user).get(NEWS)) == []

    def test_visit_time_is_updated_so_next_call_is_empty(self, auth_client, user):
        published(1)
        client = auth_client(user)

        first = client.get(NEWS).json()
        user.refresh_from_db()
        second = client.get(NEWS).json()

        assert len(first) == 1
        assert user.last_home_seen_at is not None
        assert second == []

    def test_newest_first_and_at_most_50(self, auth_client, user):
        for i in range(MAX_ITEMS + 5):
            TopicFactory(published_at=ago(hours=i + 1), title=f"{i}")

        data = auth_client(user).get(NEWS).json()

        assert len(data) == MAX_ITEMS
        assert [item["topic"]["title"] for item in data[:3]] == ["0", "1", "2"]
