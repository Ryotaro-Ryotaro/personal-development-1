"""読んだファイルを DB と照らし合わせ（予定）、下書きとして書き込む。

- 分野・教科・単元は、同じ名前があれば使い、なければ作る。値が違っても書き換えない（知らせるだけ）
- テーマは下書きで作る。同じ単元に同じ名前があれば飛ばす。update=True なら下書きだけ置き換える
- 公開はしない。公開中のテーマには触らない（docs/decisions/0013-import-as-draft.md）
"""

from dataclasses import dataclass, field

from django.db import transaction

from catalog.models import Field, Subject, Unit

from ..models import Topic
from ..services import QuestionData, TopicData, save_topic
from .parse import ImportFile, ImportFileError, Problem, TopicSpec


class Action:
    CREATE = "create"
    UPDATE = "update"
    SKIP_DRAFT = "skip_draft"
    SKIP_PUBLISHED = "skip_published"


ACTION_LABELS = {
    Action.CREATE: "下書きで作る",
    Action.UPDATE: "下書きを置き換える",
    Action.SKIP_DRAFT: "飛ばす（同じ名前の下書きがある。置き換えるなら --update）",
    Action.SKIP_PUBLISHED: "飛ばす（同じ名前で公開中。直すなら編集画面で）",
}


@dataclass
class TopicPlan:
    spec: TopicSpec
    action: str
    topic: Topic | None = None


@dataclass
class Plan:
    data: ImportFile
    field: Field | None  # None なら作る
    subject: Subject | None
    units: dict[int, Unit | None]  # 単元の番号 → あれば DB の単元
    topics: list[TopicPlan]
    notes: list[str] = field(default_factory=list)


@dataclass
class Result:
    created: list[Topic] = field(default_factory=list)
    updated: list[Topic] = field(default_factory=list)


def _only(queryset, line: int, what: str):
    found = list(queryset[:2])
    if len(found) > 1:
        message = f"{what}が 2 つ以上あります。管理画面で名前を変えてから取り込んでください"
        raise ImportFileError([Problem(line, message)])
    return found[0] if found else None


def make_plan(data: ImportFile, *, update: bool = False) -> Plan:
    """DB を読むだけで、書き込まない。"""
    spec = data.subject
    notes: list[str] = []
    field_ = Field.objects.filter(name=spec.field_name).first()
    subject = _only(Subject.objects.filter(name=spec.name), spec.line, f"教科「{spec.name}」")
    if subject is not None:
        differences = [
            label
            for label, current, wanted in (
                ("読みがな", subject.name_kana, spec.name_kana),
                ("回生", subject.year_level, spec.year_level),
                ("学期", subject.term, spec.term),
                ("分野", subject.field.name, spec.field_name),
            )
            if current != wanted
        ]
        if differences:
            notes.append(
                f"教科「{subject.name}」の{'・'.join(differences)}がファイルと違います"
                "（書き換えません。直すなら管理画面で）"
            )

    units: dict[int, Unit | None] = {}
    for unit_spec in data.units:
        unit = None
        if subject is not None:
            unit = _only(
                subject.units.filter(title=unit_spec.title),
                unit_spec.line,
                f"単元「{unit_spec.title}」",
            )
        if unit is not None and unit.order != unit_spec.order:
            notes.append(
                f"単元「{unit.title}」の番号が、サイトでは {unit.order}、ファイルでは "
                f"{unit_spec.order} です（書き換えません）"
            )
        units[unit_spec.order] = unit

    topics = []
    for topic_spec in data.topics:
        unit = units[topic_spec.unit.order]
        topic = None
        if unit is not None:
            topic = _only(
                unit.topics.filter(title=topic_spec.title),
                topic_spec.line,
                f"テーマ「{topic_spec.title}」",
            )
        if topic is None:
            action = Action.CREATE
        elif topic.is_published:
            action = Action.SKIP_PUBLISHED
        else:
            action = Action.UPDATE if update else Action.SKIP_DRAFT
        topics.append(TopicPlan(topic_spec, action, topic))

    return Plan(data, field_, subject, units, topics, notes)


def _topic_data(spec: TopicSpec, unit: Unit) -> TopicData:
    return TopicData(
        unit=unit,
        title=spec.title,
        order=spec.order,
        body=spec.body or "",
        status=Topic.Status.DRAFT,
        questions=[QuestionData(q.question, q.answer or "") for q in spec.questions],
    )


@transaction.atomic
def apply_plan(plan: Plan) -> Result:
    """予定どおりに書き込む。途中で失敗したら、すべて取り消す。"""
    spec = plan.data.subject
    subject = plan.subject
    if subject is None:
        field_ = plan.field or Field.objects.create(name=spec.field_name)
        subject = Subject(
            name=spec.name,
            name_kana=spec.name_kana,
            year_level=spec.year_level,
            term=spec.term,
            field=field_,
        )
        subject.full_clean()
        subject.save()

    units: dict[int, Unit] = {}
    for unit_spec in plan.data.units:
        unit = plan.units[unit_spec.order]
        if unit is None:
            unit = Unit.objects.create(
                subject=subject, title=unit_spec.title, order=unit_spec.order
            )
        units[unit_spec.order] = unit

    result = Result()
    for item in plan.topics:
        if item.action not in (Action.CREATE, Action.UPDATE):
            continue
        topic = save_topic(_topic_data(item.spec, units[item.spec.unit.order]), topic=item.topic)
        (result.created if item.action == Action.CREATE else result.updated).append(topic)
    return result
