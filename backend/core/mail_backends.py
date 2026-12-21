"""本番のメール: Google Apps Script のウェブアプリに HTTPS で頼み、管理者の Gmail から送る。

Render の無料プランは、外へのメールの通信（SMTP、ポート 25・465・587）を通さない。
HTTPS（443）は通るので、Gmail の SMTP の代わりにこれを使う
（docs/decisions/0014-mail-via-apps-script.md）。
ウェブアプリのコードは docs/apps-script/mail.gs。
合言葉（APPS_SCRIPT_MAIL_SECRET）が合う頼みだけを送る。
"""

import json
import urllib.error
import urllib.request
from email.utils import parseaddr

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend


class AppsScriptMailError(Exception):
    """Apps Script がメールを送れなかった（合言葉の違い、1 日の上限、URL の誤りなど）。"""


class AppsScriptEmailBackend(BaseEmailBackend):
    def send_messages(self, email_messages) -> int:
        sent = 0
        for message in email_messages:
            try:
                self._send(message)
            except Exception:
                if not self.fail_silently:
                    raise
            else:
                sent += 1
        return sent

    def _send(self, message) -> None:
        payload = {
            "secret": settings.APPS_SCRIPT_MAIL_SECRET,
            "to": list(message.to),
            "cc": list(message.cc),
            "bcc": list(message.bcc),
            "subject": message.subject,
            "body": message.body,
            # 送り主のアドレスは Apps Script を置いた Gmail になる。名前（Studia）だけを渡す
            "name": parseaddr(message.from_email)[0] or "Studia",
        }
        request = urllib.request.Request(
            settings.APPS_SCRIPT_MAIL_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            # Apps Script は答えを別の URL へ転送して返す。urllib がたどって GET で受け取る
            with urllib.request.urlopen(request, timeout=settings.EMAIL_TIMEOUT) as response:
                text = response.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            raise AppsScriptMailError(f"Apps Script が HTTP {error.code} を返しました") from error
        try:
            result = json.loads(text)
        except json.JSONDecodeError:
            # 公開の設定の誤りなどで、Google のログイン画面（HTML）が返ってきたとき
            raise AppsScriptMailError(
                "Apps Script の返事を読めません（ウェブアプリの公開の設定を確かめてください）"
            ) from None
        if not result.get("ok"):
            raise AppsScriptMailError(f"Apps Script が送れませんでした: {result.get('error')}")
