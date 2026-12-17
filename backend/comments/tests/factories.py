import factory

from accounts.tests.factories import UserFactory
from comments.models import Comment
from topics.tests.factories import TopicFactory


class CommentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Comment

    topic = factory.SubFactory(TopicFactory)
    author = factory.SubFactory(UserFactory)
    body = factory.Sequence(lambda n: f"コメント{n}")


class ReplyFactory(CommentFactory):
    parent = factory.SubFactory(CommentFactory)
    topic = factory.LazyAttribute(lambda o: o.parent.topic)
