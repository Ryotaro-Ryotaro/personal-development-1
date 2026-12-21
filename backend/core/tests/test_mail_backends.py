"""本番のメール（Apps Script 経由）。外には送らず、urlopen を差し替えて確かめる。"""

import json
import urllib.error
from types import SimpleNamespace

import pytest
from django.core.mail import EmailMessage, get_connection, send_mail

from accounts.services import send_invitation
from accounts.tests.factories import UserFactory
from core.mail_backends import AppsScriptMailError

BACKEND = "core.mail_backends.AppsScriptEmailBackend"


class FakeResponse:
    def __init__(self, text: str):
        self.text = text

    def read(self) -> bytes:
        return self.text.encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


@pytest.fixture
def apps_script(settings, monkeypatch):
    """Apps Script の代わり。頼まれた中身を calls にためて、reply.value を返す。"""
    settings.EMAIL_BACKEND = BACKEND
    settings.APPS_SCRIPT_MAIL_URL = "https://script.example/macros/s/abc/exec"
    settings.APPS_SCRIPT_MAIL_SECRET = "test-secret"
    settings.EMAIL_TIMEOUT = 20
    calls: list[dict] = []
    reply = SimpleNamespace(value='{"ok": true}')

    def fake_urlopen(request, timeout):
        calls.append(
            {
                "url": request.full_url,
                "method": request.get_method(),
                "content_type": request.get_header("Content-type"),
                "timeout": timeout,
                "payload": json.loads(request.data),
            }
        )
        if isinstance(reply.value, Exception):
            raise reply.value
        return FakeResponse(reply.value)

    monkeypatch.setattr("core.mail_backends.urllib.request.urlopen", fake_urlopen)
    return SimpleNamespace(calls=calls, reply=reply)


def test_sends_over_https_with_the_secret(apps_script):
    sent = send_mail("件名", "本文", "Studia <admin@example.com>", ["taro@example.com"])

    assert sent == 1
    (call,) = apps_script.calls
    assert (call["url"], call["method"], call["timeout"]) == (
        "https://script.example/macros/s/abc/exec",
        "POST",
        20,
    )
    assert call["content_type"] == "application/json"
    assert call["payload"] == {
        "secret": "test-secret",
        "to": ["taro@example.com"],
        "cc": [],
        "bcc": [],
        "subject": "件名",
        "body": "本文",
        "name": "Studia",
    }


@pytest.mark.parametrize(
    ("reply", "message"),
    [
        ('{"ok": false, "error": "forbidden"}', "forbidden"),
        ("<html>ログイン</html>", "公開の設定"),
        (urllib.error.HTTPError("https://x", 404, "Not Found", {}, None), "HTTP 404"),
    ],
)
def test_failures_raise(apps_script, reply, message):
    apps_script.reply.value = reply

    with pytest.raises(AppsScriptMailError, match=message) as error:
        send_mail("件名", "本文", "Studia <admin@example.com>", ["taro@example.com"])

    assert "test-secret" not in str(error.value)


def test_fail_silently_counts_only_sent_messages(apps_script):
    apps_script.reply.value = '{"ok": false, "error": "daily_quota_exceeded"}'
    connection = get_connection(BACKEND, fail_silently=True)

    sent = connection.send_messages([EmailMessage("件名", "本文", to=["taro@example.com"])])

    assert sent == 0


@pytest.mark.django_db
def test_invitation_goes_through_apps_script(apps_script, settings):
    settings.FRONTEND_URL = "https://studia.example"
    user = UserFactory(email="hanako@example.com", display_name="花子")

    send_invitation(user)

    (call,) = apps_script.calls
    payload = call["payload"]
    assert payload["to"] == ["hanako@example.com"]
    assert payload["subject"] == "【Studia】招待のお知らせ"
    assert "花子 さん" in payload["body"]
    assert "https://studia.example/invite/" in payload["body"]
