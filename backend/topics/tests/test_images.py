import pytest

from topics.models import TopicImage
from topics.tests.factories import TopicFactory, TopicImageFactory


def image_url(image):
    return f"/api/v1/topic-images/{image.pk}/"


@pytest.mark.django_db
class TestServeImage:
    def test_anonymous_cannot_see_images(self, api_client):
        image = TopicImageFactory()

        assert api_client.get(image_url(image)).status_code == 401

    def test_logged_in_user_gets_image_of_published_topic(self, auth_client, user):
        image = TopicImageFactory()

        response = auth_client(user).get(image_url(image))

        assert response.status_code == 200
        assert response["Content-Type"] == "image/png"
        assert "private" in response["Cache-Control"]
        assert b"".join(response.streaming_content).startswith(b"\x89PNG")

    def test_image_of_draft_topic_is_404_for_users(self, auth_client, user):
        image = TopicImageFactory(topic=TopicFactory(draft=True))

        assert auth_client(user).get(image_url(image)).status_code == 404

    def test_staff_can_see_image_of_draft_topic(self, auth_client, staff_user):
        image = TopicImageFactory(topic=TopicFactory(draft=True))

        assert auth_client(staff_user).get(image_url(image)).status_code == 200

    def test_unknown_image_is_404(self, auth_client, user):
        assert auth_client(user).get("/api/v1/topic-images/999999/").status_code == 404

    def test_file_name_is_not_guessable(self):
        image = TopicImageFactory()

        assert "zu" not in image.file.name
        assert image.file.name.endswith(".png")


@pytest.mark.django_db
class TestTopicDetailListsImages:
    def test_topic_detail_includes_image_ids(self, auth_client, user):
        image = TopicImageFactory(alt="グラフ")

        data = auth_client(user).get(f"/api/v1/topics/{image.topic.pk}/").json()

        assert data["images"] == [{"id": image.pk, "alt": "グラフ"}]


@pytest.mark.django_db
class TestDeleteFile:
    def test_file_is_removed_when_image_is_deleted(self):
        image = TopicImageFactory()
        storage, name = image.file.storage, image.file.name
        assert storage.exists(name)

        image.delete()

        assert not storage.exists(name)

    def test_files_are_removed_when_topic_is_deleted(self):
        image = TopicImageFactory()
        storage, name = image.file.storage, image.file.name

        image.topic.delete()

        assert not TopicImage.objects.exists()
        assert not storage.exists(name)
