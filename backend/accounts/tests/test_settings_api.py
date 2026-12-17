import pytest
from django.conf import settings
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from accounts.models import User
from accounts.tests.factories import PASSWORD, UserFactory
from accounts.tokens import issue_tokens

ME = "/api/v1/me/"
CHANGE_PASSWORD = "/api/v1/me/password/"
DELETE = "/api/v1/me/delete/"
NEW_PASSWORD = "brand-new-pass-456"


def can_login(api_client, email, password):
    response = api_client.post(
        "/api/v1/auth/login/", {"email": email, "password": password}, format="json"
    )
    return response.status_code == 200


@pytest.mark.django_db
class TestDisplayName:
    def test_change_display_name(self, auth_client, user):
        response = auth_client(user).patch(ME, {"display_name": "  新しい名前 "}, format="json")

        assert response.status_code == 200
        user.refresh_from_db()
        assert user.display_name == "新しい名前"

    def test_empty_display_name_is_rejected(self, auth_client, user):
        response = auth_client(user).patch(ME, {"display_name": "   "}, format="json")

        assert response.status_code == 400

    def test_too_long_display_name_is_rejected(self, auth_client, user):
        response = auth_client(user).patch(ME, {"display_name": "あ" * 31}, format="json")

        assert response.status_code == 400

    def test_cannot_change_email_or_become_staff(self, auth_client, user):
        auth_client(user).patch(ME, {"email": "other@example.com", "is_staff": True}, format="json")

        user.refresh_from_db()
        assert user.email != "other@example.com"
        assert not user.is_staff

    def test_anonymous_cannot_change(self, api_client):
        assert api_client.patch(ME, {"display_name": "x"}, format="json").status_code == 401


@pytest.mark.django_db
class TestChangePassword:
    def test_change_password_keeps_this_device_and_logs_out_others(self, auth_client, user):
        issue_tokens(user)  # ほかの端末

        response = auth_client(user).post(
            CHANGE_PASSWORD,
            {"current_password": PASSWORD, "new_password": NEW_PASSWORD},
            format="json",
        )

        assert response.status_code == 200
        assert response.data["access"]
        assert response.cookies[settings.REFRESH_COOKIE_NAME].value
        user.refresh_from_db()
        assert user.check_password(NEW_PASSWORD)
        # 新しく出したトークン以外はすべて無効
        outstanding = OutstandingToken.objects.filter(user=user).count()
        blacklisted = BlacklistedToken.objects.filter(token__user=user).count()
        assert outstanding - blacklisted == 1

    def test_wrong_current_password_is_rejected(self, auth_client, user):
        response = auth_client(user).post(
            CHANGE_PASSWORD,
            {"current_password": "wrong", "new_password": NEW_PASSWORD},
            format="json",
        )

        assert response.status_code == 400
        assert "current_password" in response.data
        user.refresh_from_db()
        assert user.check_password(PASSWORD)

    def test_weak_new_password_is_rejected(self, auth_client, user):
        response = auth_client(user).post(
            CHANGE_PASSWORD, {"current_password": PASSWORD, "new_password": "123"}, format="json"
        )

        assert response.status_code == 400
        assert "new_password" in response.data


@pytest.mark.django_db
class TestDeleteAccount:
    def test_delete_own_account_with_password(self, auth_client, user, other_user):
        issue_tokens(user)

        response = auth_client(user).post(DELETE, {"password": PASSWORD}, format="json")

        assert response.status_code == 204
        assert response.cookies[settings.REFRESH_COOKIE_NAME].value == ""
        assert not User.objects.filter(pk=user.pk).exists()
        assert User.objects.filter(pk=other_user.pk).exists()
        assert not can_login(auth_client(other_user), user.email, PASSWORD)

    def test_wrong_password_does_not_delete(self, auth_client, user):
        response = auth_client(user).post(DELETE, {"password": "wrong"}, format="json")

        assert response.status_code == 400
        assert User.objects.filter(pk=user.pk).exists()

    def test_anonymous_cannot_delete(self, api_client):
        assert api_client.post(DELETE, {"password": PASSWORD}, format="json").status_code == 401

    def test_token_of_deleted_user_no_longer_works(self, auth_client, user):
        client = auth_client(user)
        client.post(DELETE, {"password": PASSWORD}, format="json")

        assert client.get(ME).status_code == 401


@pytest.mark.django_db
class TestAdminDeletionUsesService:
    @pytest.fixture
    def admin_client(self, client):
        admin = User.objects.create_superuser("admin@example.com", "管理者", PASSWORD)
        client.force_login(admin)
        return client

    @pytest.fixture
    def calls(self, monkeypatch):
        import accounts.admin
        from accounts.services import delete_account

        recorded = []

        def spy(user):
            recorded.append(user.email)
            delete_account(user)

        monkeypatch.setattr(accounts.admin, "delete_account", spy)
        return recorded

    def test_delete_one_user(self, admin_client, calls):
        target = UserFactory()

        response = admin_client.post(f"/admin/accounts/user/{target.pk}/delete/", {"post": "yes"})

        assert response.status_code == 302
        assert calls == [target.email]
        assert not User.objects.filter(pk=target.pk).exists()

    def test_bulk_delete(self, admin_client, calls):
        targets = UserFactory.create_batch(2)

        admin_client.post(
            "/admin/accounts/user/",
            {
                "action": "delete_selected",
                "_selected_action": [u.pk for u in targets],
                "post": "yes",
            },
        )

        assert sorted(calls) == sorted(u.email for u in targets)
        assert not User.objects.filter(pk__in=[u.pk for u in targets]).exists()
