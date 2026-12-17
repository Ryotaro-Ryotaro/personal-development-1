import pytest
from django.core.management import CommandError, call_command
from django.test import override_settings

from accounts.models import User
from catalog.models import Field, Subject, Unit
from comments.models import Comment
from core import seed_data
from topics.models import CheckQuestion, Star, Topic, TopicImage


def counts():
    return [
        m.objects.count()
        for m in (User, Field, Subject, Unit, Topic, CheckQuestion, TopicImage, Star, Comment)
    ]


@pytest.mark.django_db
@override_settings(DEBUG=True)
def test_seed_is_idempotent():
    call_command("seed", verbosity=0)
    first = counts()
    call_command("seed", verbosity=0)

    assert counts() == first
    assert Topic.objects.filter(status=Topic.Status.DRAFT).exists()
    assert Topic.objects.published().exists()
    image = TopicImage.objects.get()
    assert f"image:{image.pk}" in image.topic.body
    assert "image:図1" not in image.topic.body
    admin = User.objects.get(email="admin@example.com")
    assert admin.is_staff and admin.check_password(seed_data.SEED_PASSWORD)


@pytest.mark.django_db
@override_settings(DEBUG=False)
def test_seed_refuses_to_run_without_debug():
    with pytest.raises(CommandError):
        call_command("seed", verbosity=0)
    assert User.objects.count() == 0
