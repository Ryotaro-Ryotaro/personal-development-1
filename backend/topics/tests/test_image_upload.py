from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from topics.models import TopicImage
from topics.tests.factories import TopicFactory, TopicImageFactory


def image_file(fmt="PNG", name="zu.png", size=(8, 8)):
    buffer = BytesIO()
    Image.new("RGB", size, "white").save(buffer, format=fmt)
    return SimpleUploadedFile(name, buffer.getvalue())


def upload(client, topic, file, alt="グラフ"):
    return client.post(
        f"/api/v1/editor/topics/{topic.pk}/images/", {"file": file, "alt": alt}, format="multipart"
    )


@pytest.mark.django_db
class TestUpload:
    def test_non_admin_cannot_upload_or_delete(self, auth_client, user):
        topic = TopicFactory()
        image = TopicImageFactory(topic=topic)
        client = auth_client(user)

        assert upload(client, topic, image_file()).status_code == 403
        assert client.delete(f"/api/v1/editor/images/{image.pk}/").status_code == 403
        assert TopicImage.objects.count() == 1

    def test_anonymous_cannot_upload(self, api_client):
        assert upload(api_client, TopicFactory(), image_file()).status_code == 401

    def test_upload_png_returns_markdown_and_touches_published_topic(self, auth_client, staff_user):
        topic = TopicFactory()
        before = topic.content_updated_at

        response = upload(auth_client(staff_user), topic, image_file())

        assert response.status_code == 201
        image = TopicImage.objects.get()
        assert response.json() == {
            "id": image.pk,
            "alt": "グラフ",
            "markdown": f"![グラフ](image:{image.pk})",
        }
        topic.refresh_from_db()
        assert topic.content_updated_at > before

    def test_upload_to_draft_keeps_dates_empty(self, auth_client, staff_user):
        topic = TopicFactory(draft=True)

        upload(auth_client(staff_user), topic, image_file())

        topic.refresh_from_db()
        assert topic.content_updated_at is None

    @pytest.mark.parametrize(("fmt", "ext"), [("JPEG", ".jpg"), ("WEBP", ".webp")])
    def test_jpeg_and_webp_are_accepted(self, auth_client, staff_user, fmt, ext):
        response = upload(auth_client(staff_user), TopicFactory(), image_file(fmt, "zu.png"))

        assert response.status_code == 201
        # 拡張子は中身の形式で決まる
        assert TopicImage.objects.get().file.name.endswith(ext)

    def test_svg_is_rejected(self, auth_client, staff_user):
        svg = SimpleUploadedFile(
            "zu.svg",
            b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
            content_type="image/svg+xml",
        )

        response = upload(auth_client(staff_user), TopicFactory(), svg)

        assert response.status_code == 400
        assert not TopicImage.objects.exists()

    def test_file_that_only_pretends_to_be_png_is_rejected(self, auth_client, staff_user):
        fake = SimpleUploadedFile("zu.png", b"this is not an image", content_type="image/png")

        assert upload(auth_client(staff_user), TopicFactory(), fake).status_code == 400

    def test_other_image_formats_are_rejected(self, auth_client, staff_user):
        response = upload(auth_client(staff_user), TopicFactory(), image_file("GIF", "zu.gif"))

        assert response.status_code == 400

    def test_file_over_5mb_is_rejected(self, auth_client, staff_user):
        big = SimpleUploadedFile("zu.png", b"\x89PNG" + b"0" * (5 * 1024 * 1024))

        response = upload(auth_client(staff_user), TopicFactory(), big)

        assert response.status_code == 400
        assert "5MB" in str(response.json())

    def test_alt_is_required(self, auth_client, staff_user):
        response = upload(auth_client(staff_user), TopicFactory(), image_file(), alt="")

        assert response.status_code == 400

    def test_unknown_topic_is_404(self, auth_client, staff_user):
        response = auth_client(staff_user).post(
            "/api/v1/editor/topics/999999/images/",
            {"file": image_file(), "alt": "x"},
            format="multipart",
        )

        assert response.status_code == 404


@pytest.mark.django_db
class TestDelete:
    def test_delete_removes_file_and_touches_topic(self, auth_client, staff_user):
        image = TopicImageFactory()
        storage, name = image.file.storage, image.file.name
        before = image.topic.content_updated_at

        response = auth_client(staff_user).delete(f"/api/v1/editor/images/{image.pk}/")

        assert response.status_code == 204
        assert not TopicImage.objects.exists()
        assert not storage.exists(name)
        image.topic.refresh_from_db()
        assert image.topic.content_updated_at > before
