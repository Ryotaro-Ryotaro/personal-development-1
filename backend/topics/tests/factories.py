import factory
from django.utils import timezone

from catalog.tests.factories import UnitFactory
from topics.models import CheckQuestion, Topic, TopicImage


class TopicFactory(factory.django.DjangoModelFactory):
    """公開中のテーマ。下書きは TopicFactory(draft=True)。"""

    class Meta:
        model = Topic

    class Params:
        draft = factory.Trait(status=Topic.Status.DRAFT, published_at=None, content_updated_at=None)

    unit = factory.SubFactory(UnitFactory)
    title = factory.Sequence(lambda n: f"テーマ{n}")
    order = factory.Sequence(lambda n: n)
    body = "## 考え方\n\n一次方程式 $ax + b = 0$ を解く。"
    status = Topic.Status.PUBLISHED
    published_at = factory.LazyFunction(timezone.now)
    content_updated_at = factory.LazyAttribute(lambda o: o.published_at)


class CheckQuestionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = CheckQuestion

    topic = factory.SubFactory(TopicFactory)
    order = factory.Sequence(lambda n: n)
    question = "$3x - 6 = 0$ を解け。"
    answer = "$x = 2$。両辺に $6$ を足して $3$ で割る。"


class TopicImageFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = TopicImage

    topic = factory.SubFactory(TopicFactory)
    file = factory.django.ImageField(format="PNG", filename="zu.png", width=16, height=16)
    alt = "テスト用の図"
