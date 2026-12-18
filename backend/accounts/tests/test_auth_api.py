from datetime import timedelta

import pytest
from django.conf import settings
from django.utils import timezone

from accounts.models import RotatedRefreshToken, User
from accounts.tests.factories import PASSWORD, UserFactory

LOGIN = "/api/v1/auth/login/"
REFRESH = "/api/v1/auth/refresh/"
LOGOUT = "/api/v1/auth/logout/"
ME = "/api/v1/me/"
COOKIE = settings.REFRESH_COOKIE_NAME


def login(api_client, email, password=PASSWORD):
    return api_client.post(LOGIN, {"email": email, "password": password}, format="json")


@pytest.mark.django_db
class TestLogin:
    def test_login_returns_access_token_and_sets_refresh_cookie(self, api_client, user):
        response = login(api_client, user.email)

        assert response.status_code == 200
        assert response.data["access"]
        assert response.data["user"]["email"] == user.email
        cookie = response.cookies[COOKIE]
        assert cookie.value
        assert cookie["httponly"]
        assert cookie["path"] == "/api/v1/auth/"
        assert cookie["samesite"] == "Lax"
        # リフレッシュトークンは本文に入れない
        assert "refresh" not in response.data

    def test_email_is_case_insensitive(self, api_client, user):
        response = login(api_client, user.email.upper())

        assert response.status_code == 200

    def test_wrong_password_and_unknown_account_get_the_same_answer(self, api_client, user):
        wrong_password = login(api_client, user.email, "wrong-password")
        unknown = login(api_client, "nobody@example.com")

        assert wrong_password.status_code == unknown.status_code == 400
        assert wrong_password.data == unknown.data

    def test_inactive_user_cannot_login(self, api_client):
        user = UserFactory(is_active=False)

        response = login(api_client, user.email)

        assert response.status_code == 400

    def test_user_without_password_cannot_login(self, api_client):
        user = User.objects.create_user("invited@example.com", "まだ招待中")

        response = login(api_client, user.email, "")

        assert response.status_code == 400

    def test_login_is_rate_limited(self, api_client, user):
        for _ in range(10):
            login(api_client, user.email, "wrong-password")

        response = login(api_client, user.email)

        assert response.status_code == 429

    def test_there_is_no_signup_api(self, api_client):
        for path in ["/api/v1/auth/signup/", "/api/v1/auth/register/", "/api/v1/users/"]:
            assert api_client.post(path, {}, format="json").status_code == 404


@pytest.mark.django_db
class TestRefreshAndLogout:
    def test_refresh_gives_new_access_token_and_rotates_cookie(self, api_client, user):
        old = login(api_client, user.email).cookies[COOKIE].value

        response = api_client.post(REFRESH)

        assert response.status_code == 200
        assert response.data["access"]
        new = response.cookies[COOKIE].value
        assert new != old

        # 使ったリフレッシュトークンは、取り直してから 60 秒を過ぎると使えない（#87）
        RotatedRefreshToken.objects.update(rotated_at=timezone.now() - timedelta(seconds=61))
        api_client.cookies[COOKIE] = old
        assert api_client.post(REFRESH).status_code == 401

    def test_refresh_without_cookie_is_401(self, api_client):
        assert api_client.post(REFRESH).status_code == 401

    def test_refresh_with_broken_cookie_is_401(self, api_client):
        api_client.cookies[COOKIE] = "broken"

        assert api_client.post(REFRESH).status_code == 401

    def test_refresh_fails_after_user_is_deactivated(self, api_client, user):
        login(api_client, user.email)
        user.is_active = False
        user.save()

        assert api_client.post(REFRESH).status_code == 401

    def test_refresh_fails_after_user_is_deleted(self, api_client, user):
        login(api_client, user.email)
        user.delete()

        assert api_client.post(REFRESH).status_code == 401

    def test_logout_blacklists_refresh_token_and_deletes_cookie(self, api_client, user):
        token = login(api_client, user.email).cookies[COOKIE].value

        response = api_client.post(LOGOUT)

        assert response.status_code == 204
        assert response.cookies[COOKIE].value == ""
        api_client.cookies[COOKIE] = token
        assert api_client.post(REFRESH).status_code == 401

    def test_logout_without_cookie_is_ok(self, api_client):
        assert api_client.post(LOGOUT).status_code == 204


@pytest.mark.django_db
class TestMe:
    def test_anonymous_gets_401(self, api_client):
        assert api_client.get(ME).status_code == 401

    def test_returns_own_profile(self, auth_client, user):
        response = auth_client(user).get(ME)

        assert response.status_code == 200
        assert response.data == {
            "id": user.id,
            "email": user.email,
            "display_name": user.display_name,
            "is_staff": False,
        }

    def test_access_token_from_login_works(self, api_client, user):
        access = login(api_client, user.email).data["access"]
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

        assert api_client.get(ME).status_code == 200

    def test_inactive_users_token_is_rejected(self, auth_client, user):
        client = auth_client(user)
        user.is_active = False
        user.save()

        assert client.get(ME).status_code == 401
