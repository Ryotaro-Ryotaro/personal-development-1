import factory

from catalog.models import Field, Subject, Unit


class FieldFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Field

    name = factory.Sequence(lambda n: f"分野{n}")


class SubjectFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Subject

    name = factory.Sequence(lambda n: f"教科{n}")
    name_kana = factory.Sequence(lambda n: f"きょうか{n}")
    year_level = 1
    term = Subject.Term.SECOND
    field = factory.SubFactory(FieldFactory)


class UnitFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Unit

    subject = factory.SubFactory(SubjectFactory)
    title = factory.Sequence(lambda n: f"単元{n}")
    order = factory.Sequence(lambda n: n)
