import pytest
from django.core.management import call_command
from django.db import IntegrityError

from accounts.models import User


@pytest.mark.django_db
class TestUserManager:
    def test_create_user_with_password(self):
        user = User.objects.create_user("taro@example.com", "たろう", "secret-pass-123")

        assert user.email == "taro@example.com"
        assert user.check_password("secret-pass-123")
        assert not user.is_staff
        assert user.is_active
        assert user.last_home_seen_at is None

    def test_create_user_without_password_gets_unusable_password(self):
        user = User.objects.create_user("taro@example.com", "たろう")

        assert not user.has_usable_password()

    def test_email_is_lowercased(self):
        user = User.objects.create_user("Taro@Example.COM", "たろう")

        assert user.email == "taro@example.com"

    def test_duplicate_email_is_rejected(self):
        User.objects.create_user("taro@example.com", "たろう")

        with pytest.raises(IntegrityError):
            User.objects.create_user("TARO@example.com", "別のたろう")

    def test_create_superuser(self):
        user = User.objects.create_superuser("admin@example.com", "管理者", "secret-pass-123")

        assert user.is_staff
        assert user.is_superuser

    def test_createsuperuser_command_uses_email(self, monkeypatch):
        monkeypatch.setenv("DJANGO_SUPERUSER_PASSWORD", "secret-pass-123")

        call_command(
            "createsuperuser",
            "--noinput",
            email="admin@example.com",
            display_name="管理者",
            verbosity=0,
        )

        user = User.objects.get(email="admin@example.com")
        assert user.is_superuser
        assert user.check_password("secret-pass-123")


@pytest.mark.django_db
class TestUserAdmin:
    def test_admin_creates_user_with_unusable_password(self, client):
        admin = User.objects.create_superuser("admin@example.com", "管理者", "secret-pass-123")
        client.force_login(admin)

        response = client.post(
            "/admin/accounts/user/add/",
            {"email": "Hanako@Example.com", "display_name": "はなこ"},
        )

        assert response.status_code == 302
        user = User.objects.get(email="hanako@example.com")
        assert user.display_name == "はなこ"
        assert not user.has_usable_password()

    def test_admin_rejects_duplicate_email(self, client):
        admin = User.objects.create_superuser("admin@example.com", "管理者", "secret-pass-123")
        client.force_login(admin)
        User.objects.create_user("hanako@example.com", "はなこ")

        response = client.post(
            "/admin/accounts/user/add/",
            {"email": "HANAKO@example.com", "display_name": "はなこ 2"},
        )

        assert response.status_code == 200
        assert User.objects.filter(email="hanako@example.com").count() == 1

    def test_non_staff_cannot_open_admin(self, client, user):
        client.force_login(user)

        response = client.get("/admin/")

        assert response.status_code == 302
        assert "/admin/login/" in response["Location"]
