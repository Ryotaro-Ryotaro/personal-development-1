from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from catalog.models import Field, Subject, Unit
from core import seed_data
from topics.models import CheckQuestion, Topic


class Command(BaseCommand):
    help = "開発用のサンプルデータを入れる（何度実行しても同じ状態になる）。本番では動かない。"

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed は開発用です（DEBUG=True のときだけ動きます）。")

        with transaction.atomic():
            users = self.seed_users()
            self.seed_catalog()
            self.seed_topics(users["admin@example.com"])

        self.stdout.write(self.style.SUCCESS("サンプルデータを入れました。"))
        self.stdout.write(f"ログイン: admin@example.com / {seed_data.SEED_PASSWORD}（管理者）")
        self.stdout.write(f"ログイン: taro@example.com / {seed_data.SEED_PASSWORD}")

    def seed_users(self) -> dict[str, User]:
        users = {}
        for email, display_name, is_staff in seed_data.USERS:
            user = User.objects.filter(email=email).first()
            if user is None:
                user = User.objects.create_user(email, display_name, seed_data.SEED_PASSWORD)
            user.display_name = display_name
            user.is_staff = is_staff
            user.is_superuser = is_staff
            user.save()
            users[email] = user
        return users

    def seed_catalog(self) -> None:
        for name in seed_data.FIELDS:
            Field.objects.get_or_create(name=name)
        for name, kana, year, term, field_name in seed_data.SUBJECTS:
            subject, _ = Subject.objects.update_or_create(
                name=name,
                defaults={
                    "name_kana": kana,
                    "year_level": year,
                    "term": term,
                    "field": Field.objects.get(name=field_name),
                },
            )
            for order, title in enumerate(seed_data.UNITS[name], start=1):
                Unit.objects.update_or_create(
                    subject=subject, title=title, defaults={"order": order}
                )

    def seed_topics(self, admin: User) -> None:
        now = timezone.now()
        for (
            subject_name,
            unit_title,
            title,
            order,
            body,
            is_published,
            days_ago,
            questions,
        ) in seed_data.TOPICS:
            unit = Unit.objects.get(subject__name=subject_name, title=unit_title)
            published_at = now - timedelta(days=days_ago) if is_published else None
            topic, created = Topic.objects.get_or_create(
                unit=unit,
                title=title,
                defaults={
                    "order": order,
                    "body": body,
                    "status": Topic.Status.PUBLISHED if is_published else Topic.Status.DRAFT,
                    "published_at": published_at,
                    "content_updated_at": published_at,
                    "created_by": admin,
                },
            )
            if not created:
                # 2 回目以降は中身だけそろえ、日時は最初のまま残す
                topic.order = order
                topic.body = body
                topic.save(update_fields=["order", "body", "updated_at"])
            topic.questions.all().delete()
            CheckQuestion.objects.bulk_create(
                CheckQuestion(topic=topic, order=i, question=q, answer=a)
                for i, (q, a) in enumerate(questions, start=1)
            )
