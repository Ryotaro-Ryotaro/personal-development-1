"""メール送信の共通処理。本文はプレーンテキストのテンプレート（templates/emails/）で書く。"""

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string


def send_templated_email(name: str, to: list[str], context: dict) -> None:
    """templates/emails/{name}_subject.txt と {name}_body.txt でメールを送る。"""
    subject = render_to_string(f"emails/{name}_subject.txt", context).strip()
    body = render_to_string(f"emails/{name}_body.txt", context)
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, to)
