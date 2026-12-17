from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import TopicImage


@receiver(post_delete, sender=TopicImage)
def delete_image_file(sender, instance: TopicImage, **kwargs):
    """図を消したら（テーマごと消したときも）、保存してあるファイルも消す。"""
    if instance.file:
        instance.file.delete(save=False)
