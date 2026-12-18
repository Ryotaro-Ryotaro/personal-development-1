"""再読み込みや 2 つのタブで、リフレッシュが重なったときにログインが切れないこと（#87）。"""

from datetime import timedelta

import pytest
from django.conf import settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import RotatedRefreshToken
from accounts.services import change_password
from accounts.tests.factories import PASSWORD

LOGIN = "/api/v1/auth/login/"
REFRESH = "/api/v1/auth/refresh/"
LOGOUT = "/api/v1/auth/logout/"
COOKIE = settings.REFRESH_COOKIE_NAME


def logged_in_cookie(user) -> str:
    client = APIClient()
    response = client.post(LOGIN, {"email": user.email, "password": PASSWORD}, format="json")
    return response.cookies[COOKIE].value


def refresh_with(cookie: str):
    """その Cookie を持った別のタブ（ブラウザ）として取り直す。"""
    client = APIClient()
    client.cookies[COOKIE] = cookie
    return client.post(REFRESH)


def age_rotations(seconds: int) -> None:
    RotatedRefreshToken.objects.update(rotated_at=timezone.now() - timedelta(seconds=seconds))


@pytest.mark.django_db
class TestRace:
    def test_same_cookie_twice_in_a_row_both_succeed(self, user):
        """読み込み直しで 1 回目の応答を受け取れず、2 回目に同じ古い Cookie を送っても切れない。"""
        cookie = logged_in_cookie(user)

        first = refresh_with(cookie)
        second = refresh_with(cookie)

        assert first.status_code == 200
        assert second.status_code == 200
        # どちらの新しい Cookie も、そのあと使える
        assert refresh_with(first.cookies[COOKIE].value).status_code == 200
        assert refresh_with(second.cookies[COOKIE].value).status_code == 200

    def test_old_cookie_stops_working_after_grace(self, user):
        cookie = logged_in_cookie(user)
        refresh_with(cookie)

        age_rotations(61)

        assert refresh_with(cookie).status_code == 401

    def test_failed_refresh_does_not_delete_cookie(self, user):
        """失敗したときに Cookie を消すと、ほかのタブの新しい Cookie まで消えてしまう。"""
        response = refresh_with("broken")

        assert response.status_code == 401
        assert COOKIE not in response.cookies


@pytest.mark.django_db
class TestGraceDoesNotWeakenSecurity:
    def test_logout_ends_grace(self, user):
        cookie = logged_in_cookie(user)
        new_cookie = refresh_with(cookie).cookies[COOKIE].value
        client = APIClient()
        client.cookies[COOKIE] = new_cookie

        assert client.post(LOGOUT).status_code == 204
        # ログアウトしたら、古い Cookie でも新しい Cookie でも戻れない
        assert refresh_with(cookie).status_code == 401
        assert refresh_with(new_cookie).status_code == 401

    def test_password_change_ends_grace(self, user):
        cookie = logged_in_cookie(user)
        refresh_with(cookie)

        change_password(user, PASSWORD, "brand-new-pass-456")

        assert refresh_with(cookie).status_code == 401

    def test_deactivated_user_gets_no_grace(self, user):
        cookie = logged_in_cookie(user)
        refresh_with(cookie)
        user.is_active = False
        user.save()

        assert refresh_with(cookie).status_code == 401

    def test_forged_cookie_gets_no_grace(self, user):
        cookie = logged_in_cookie(user)
        refresh_with(cookie)
        header, payload, signature = cookie.split(".")

        assert refresh_with(f"{header}.{payload}.{signature[:-2]}xx").status_code == 401

    def test_access_token_is_not_accepted_as_refresh(self, user):
        client = APIClient()
        access = client.post(
            LOGIN, {"email": user.email, "password": PASSWORD}, format="json"
        ).data["access"]

        assert refresh_with(access).status_code == 401

    def test_old_grace_records_are_cleaned_up(self, user):
        cookie = logged_in_cookie(user)
        second = refresh_with(cookie).cookies[COOKIE].value
        age_rotations(120)

        refresh_with(second)

        # 古い記録は片付き、今回の記録だけ残る
        assert RotatedRefreshToken.objects.count() == 1
