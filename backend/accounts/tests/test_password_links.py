import re
from datetime import timedelta

import pytest
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core import mail
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken

from accounts.models import User
from accounts.services import send_invitation
from accounts.tests.factories import PASSWORD, UserFactory
from accounts.tokens import issue_tokens

ACCEPT = "/api/v1/auth/invitations/accept/"
RESET = "/api/v1/auth/password-reset/"
CONFIRM = "/api/v1/auth/password-reset/confirm/"
NEW_PASSWORD = "brand-new-pass-456"


def link_parts(message, kind):
    match = re.search(rf"http://localhost:5173/{kind}/([^/\s]+)/([^/\s]+)", message.body)
    assert match, message.body
    return match.group(1), match.group(2)


def can_login(api_client, email, password):
    response = api_client.post(
        "/api/v1/auth/login/", {"email": email, "password": password}, format="json"
    )
    return response.status_code == 200


@pytest.fixture
def invited(db):
    return User.objects.create_user("invited@example.com", "招待された人")


@pytest.mark.django_db
class TestInvitation:
    def test_admin_action_sends_invitation(self, client, invited):
        admin = User.objects.create_superuser("admin@example.com", "管理者", PASSWORD)
        client.force_login(admin)

        response = client.post(
            "/admin/accounts/user/",
            {"action": "send_invitation_email", "_selected_action": [invited.pk]},
        )

        assert response.status_code == 302
        assert len(mail.outbox) == 1
        assert mail.outbox[0].to == ["invited@example.com"]
        assert "招待" in mail.outbox[0].subject
        link_parts(mail.outbox[0], "invite")

    def test_admin_action_skips_inactive_users(self, client):
        admin = User.objects.create_superuser("admin@example.com", "管理者", PASSWORD)
        stopped = UserFactory(is_active=False)
        client.force_login(admin)

        client.post(
            "/admin/accounts/user/",
            {"action": "send_invitation_email", "_selected_action": [stopped.pk]},
        )

        assert mail.outbox == []

    def test_accept_sets_password_and_user_can_login(self, api_client, invited):
        send_invitation(invited)
        uid, token = link_parts(mail.outbox[0], "invite")

        response = api_client.post(
            ACCEPT, {"uid": uid, "token": token, "new_password": NEW_PASSWORD}, format="json"
        )

        assert response.status_code == 204
        assert can_login(api_client, "invited@example.com", NEW_PASSWORD)

    def test_link_cannot_be_used_twice(self, api_client, invited):
        send_invitation(invited)
        uid, token = link_parts(mail.outbox[0], "invite")
        data = {"uid": uid, "token": token, "new_password": NEW_PASSWORD}
        api_client.post(ACCEPT, data, format="json")

        response = api_client.post(
            ACCEPT, {**data, "new_password": "another-pass-789"}, format="json"
        )

        assert response.status_code == 400
        assert response.data["code"] == "invalid_link"
        assert can_login(api_client, "invited@example.com", NEW_PASSWORD)

    def test_expired_link_cannot_be_used(self, api_client, invited, monkeypatch):
        send_invitation(invited)
        uid, token = link_parts(mail.outbox[0], "invite")
        later = PasswordResetTokenGenerator()._now() + timedelta(days=3, minutes=1)
        monkeypatch.setattr(PasswordResetTokenGenerator, "_now", lambda self: later)

        response = api_client.post(
            ACCEPT, {"uid": uid, "token": token, "new_password": NEW_PASSWORD}, format="json"
        )

        assert response.status_code == 400
        assert response.data["code"] == "invalid_link"

    @pytest.mark.parametrize(
        ("uid", "token"), [("bm9wZQ", "bad-token"), ("!!!", "x"), ("OTk5OTk", "1-2")]
    )
    def test_bogus_links_are_rejected(self, api_client, invited, uid, token):
        response = api_client.post(
            ACCEPT, {"uid": uid, "token": token, "new_password": NEW_PASSWORD}, format="json"
        )

        assert response.status_code == 400
        assert response.data["code"] == "invalid_link"

    def test_weak_password_is_rejected(self, api_client, invited):
        send_invitation(invited)
        uid, token = link_parts(mail.outbox[0], "invite")

        response = api_client.post(
            ACCEPT, {"uid": uid, "token": token, "new_password": "1234"}, format="json"
        )

        assert response.status_code == 400
        assert "new_password" in response.data
        invited.refresh_from_db()
        assert not invited.has_usable_password()


@pytest.mark.django_db
class TestPasswordReset:
    def test_sends_mail_to_existing_user(self, api_client, user):
        response = api_client.post(RESET, {"email": user.email.upper()}, format="json")

        assert response.status_code == 204
        assert len(mail.outbox) == 1
        assert mail.outbox[0].to == [user.email]
        link_parts(mail.outbox[0], "password-reset")

    def test_unknown_email_gets_same_response_without_mail(self, api_client, user):
        response = api_client.post(RESET, {"email": "nobody@example.com"}, format="json")

        assert response.status_code == 204
        assert mail.outbox == []

    def test_inactive_and_invited_users_get_no_mail(self, api_client, invited):
        stopped = UserFactory(is_active=False)

        api_client.post(RESET, {"email": stopped.email}, format="json")
        api_client.post(RESET, {"email": invited.email}, format="json")

        assert mail.outbox == []

    def test_confirm_changes_password_and_logs_out_other_devices(self, api_client, user):
        issue_tokens(user)  # ほかの端末でログインしている
        api_client.post(RESET, {"email": user.email}, format="json")
        uid, token = link_parts(mail.outbox[0], "password-reset")

        response = api_client.post(
            CONFIRM, {"uid": uid, "token": token, "new_password": NEW_PASSWORD}, format="json"
        )

        assert response.status_code == 204
        assert can_login(api_client, user.email, NEW_PASSWORD)
        assert not can_login(api_client, user.email, PASSWORD)
        assert BlacklistedToken.objects.filter(token__user=user).count() >= 1

    def test_reset_request_is_rate_limited(self, api_client):
        for _ in range(10):
            api_client.post(RESET, {"email": "nobody@example.com"}, format="json")

        response = api_client.post(RESET, {"email": "nobody@example.com"}, format="json")

        assert response.status_code == 429
