import pytest
from django.test import override_settings

from core import views


@pytest.fixture
def dist(tmp_path):
    """ビルドした画面のふり（index.html だけ）。"""
    (tmp_path / "index.html").write_text("<!doctype html><title>Studia</title>", encoding="utf-8")
    views._read_index.cache_clear()
    yield tmp_path
    views._read_index.cache_clear()


@pytest.mark.django_db
class TestSpaIndex:
    @pytest.mark.parametrize("path", ["/", "/login", "/topics/12", "/editor/topics/new"])
    def test_app_urls_return_index_html(self, client, dist, path):
        with override_settings(WHITENOISE_ROOT=dist):
            response = client.get(path)

        assert response.status_code == 200
        assert b"<title>Studia</title>" in response.content
        assert response["Cache-Control"] == "no-cache"

    def test_api_and_admin_are_not_swallowed(self, client, dist):
        with override_settings(WHITENOISE_ROOT=dist):
            assert client.get("/admin/").status_code == 302  # 管理画面のログインへ
            assert client.get("/admin").status_code == 301  # /admin/ へ
            assert client.get("/api/v1/fields/").status_code == 401

    def test_unknown_api_url_is_json_404(self, client, dist):
        with override_settings(WHITENOISE_ROOT=dist, DEBUG=False):
            response = client.get("/api/v1/no-such-thing/")

        assert response.status_code == 404
        assert response["Content-Type"] == "application/json"

    def test_without_build_it_says_so(self, client, tmp_path):
        views._read_index.cache_clear()
        with override_settings(WHITENOISE_ROOT=tmp_path):
            response = client.get("/")

        assert response.status_code == 404
        assert "npm run build" in response.content.decode()
