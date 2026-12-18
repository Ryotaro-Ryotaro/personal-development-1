from datetime import timedelta
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageDraw

from accounts.models import User
from catalog.models import Field, Subject, Unit
from comments.models import Comment
from core import seed_data
from topics.models import CheckQuestion, Star, Topic, TopicImage


class Command(BaseCommand):
    help = "開発用のサンプルデータを入れる（何度実行しても同じ状態になる）。本番では動かない。"

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed は開発用です（DEBUG=True のときだけ動きます）。")

        with transaction.atomic():
            users = self.seed_users()
            self.seed_catalog()
            self.seed_topics(users["admin@example.com"])
            self.seed_stars(users)
            self.seed_comments(users)

        self.stdout.write(self.style.SUCCESS("サンプルデータを入れました。"))
        self.stdout.write(f"ログイン: admin@example.com / {seed_data.SEED_PASSWORD}（管理者）")
        self.stdout.write(f"ログイン: taro@example.com / {seed_data.SEED_PASSWORD}")

    def seed_users(self) -> dict[str, User]:
        users = {}
        for email, display_name, is_staff in seed_data.USERS:
            user = User.objects.filter(email=email).first()
            if user is None:
                user = User.objects.create_user(email, display_name, seed_data.SEED_PASSWORD)
            # サンプルのアカウントは、実行するたびにパスワードも決まったものにそろえる
            user.set_password(seed_data.SEED_PASSWORD)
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
            self.seed_images(topic)
            topic.questions.all().delete()
            CheckQuestion.objects.bulk_create(
                CheckQuestion(topic=topic, order=i, question=q, answer=a)
                for i, (q, a) in enumerate(questions, start=1)
            )

    def seed_stars(self, users: dict[str, User]) -> None:
        for email, titles in seed_data.STARS.items():
            for title in titles:
                Star.objects.get_or_create(user=users[email], topic=Topic.objects.get(title=title))

    def seed_comments(self, users: dict[str, User]) -> None:
        # 作り直す（seed のときは管理者へのメールを送らないよう、サービス関数を通さない）
        for title, email, body, replies in seed_data.COMMENTS:
            topic = Topic.objects.get(title=title)
            Comment.objects.filter(topic=topic).delete()
            root = Comment.objects.create(topic=topic, author=users[email], body=body)
            for reply_email, reply_body in replies:
                Comment.objects.create(
                    topic=topic, author=users[reply_email], body=reply_body, parent=root
                )

    def seed_images(self, topic: Topic) -> None:
        """図を作り直し、本文の image:図1 のような仮の名前を、図の番号に置き換える。"""
        images = seed_data.IMAGES.get(topic.title, [])
        if not images:
            return
        for old in topic.images.all():
            old.delete()
        for placeholder, alt in images:
            image = TopicImage(topic=topic, alt=alt)
            image.file.save("seed.png", ContentFile(draw_graph()), save=True)
            topic.body = topic.body.replace(f"image:{placeholder}", f"image:{image.pk}")
        topic.save(update_fields=["body", "updated_at"])


def draw_graph() -> bytes:
    """白黒の簡単なグラフ（y = 2x + 4 と x 軸）を描いた PNG。"""
    width, height = 480, 320
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    ox, oy, scale = 320, 240, 40
    draw.line([(16, oy), (width - 16, oy)], fill="#9e9e9e", width=2)  # x 軸
    draw.line([(ox, 16), (ox, height - 16)], fill="#9e9e9e", width=2)  # y 軸
    points = [(ox + x * scale, oy - (2 * x + 4) * scale) for x in (-7, 1)]
    draw.line(points, fill="#111111", width=4)
    cx, cy = ox - 2 * scale, oy
    draw.ellipse([(cx - 8, cy - 8), (cx + 8, cy + 8)], fill="#111111")  # 交点 (-2, 0)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()
