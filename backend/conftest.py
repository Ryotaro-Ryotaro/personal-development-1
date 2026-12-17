import pytest
from rest_framework.test import APIClient

from accounts.tests.factories import PASSWORD, StaffUserFactory, UserFactory  # noqa: F401


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return UserFactory()


@pytest.fixture
def other_user(db):
    return UserFactory()


@pytest.fixture
def staff_user(db):
    return StaffUserFactory()


@pytest.fixture(autouse=True)
def _clear_cache():
    """回数制限の数はキャッシュに入るので、テストごとに消す。"""
    from django.core.cache import cache

    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def auth_client(api_client):
    """ログインした状態の APIClient を作る。auth_client(user) のように使う。"""

    def _login(user):
        from accounts.tokens import issue_tokens

        access, _ = issue_tokens(user)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        return api_client

    return _login


@pytest.fixture(autouse=True)
def _media_root(settings, tmp_path):
    """テストで保存する画像は、一時フォルダに入れる（backend/media を汚さない）。"""
    settings.MEDIA_ROOT = tmp_path / "media"
