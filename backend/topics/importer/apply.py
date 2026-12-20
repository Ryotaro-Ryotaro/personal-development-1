"""読んだファイルを DB と照らし合わせ（予定）、下書きとして書き込む。

- 分野・教科・単元は、同じ名前があれば使い、なければ作る。値が違っても書き換えない（知らせるだけ）
- テーマは下書きで作る。同じ単元に同じ名前があれば飛ばす。update=True なら下書きだけ置き換える
- 公開はしない。公開中のテーマには触らない（docs/decisions/0013-import-as-draft.md）
- 図は、書き込むテーマの分だけアップロードする。置き換えたテーマの古い図は、書き込みが済んでから消す
"""

import logging
from dataclasses import dataclass, field
from pathlib import Path

from django.core.files import File
from django.db import transaction

from catalog.models import Field, Subject, Unit

from ..models import Topic, TopicImage
from ..services import QuestionData, TopicData, save_topic
from .figures import FigureFile, find_figure_files, replace_figure_names
from .parse import ImportFile, ImportFileError, Problem, TopicSpec

logger = logging.getLogger(__name__)


class Action:
    CREATE = "create"
    UPDATE = "update"
    SKIP_DRAFT = "skip_draft"
    SKIP_PUBLISHED = "skip_published"


WRITES = (Action.CREATE, Action.UPDATE)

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
    figure_files: dict[str, FigureFile] = field(default_factory=dict)
    missing_figures: list[str] = field(default_factory=list)  # 名前のまま取り込む図


@dataclass
class Result:
    created: list[Topic] = field(default_factory=list)
    updated: list[Topic] = field(default_factory=list)
    uploaded: list[str] = field(default_factory=list)  # アップロードしたファイルの保存先の名前
    leftover_images: list[int] = field(default_factory=list)  # 消せなかった古い図


def _only(queryset, line: int, what: str):
    found = list(queryset[:2])
    if len(found) > 1:
        message = f"{what}が 2 つ以上あります。管理画面で名前を変えてから取り込んでください"
        raise ImportFileError([Problem(line, message)])
    return found[0] if found else None


def make_plan(
    data: ImportFile,
    *,
    figure_dir: Path,
    update: bool = False,
    allow_missing_figures: bool = False,
) -> Plan:
    """DB と図のファイルを読むだけで、書き込まない。"""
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

    figures = [f for item in topics if item.action in WRITES for f in item.spec.figures or []]
    files, missing, problems = find_figure_files(figures, figure_dir)
    if missing and not allow_missing_figures:
        problems += [
            Problem(
                f.line, f"図 {f.name} のファイル（{f.name}.png など）が {figure_dir} にありません"
            )
            for f in missing
        ]
    if problems:
        raise ImportFileError(problems)

    plan = Plan(data, field_, subject, units, topics, notes)
    plan.figure_files = files
    plan.missing_figures = [f.name for f in missing]
    return plan


def _topic_data(spec: TopicSpec, unit: Unit, numbers: dict[str, int]) -> TopicData:
    return TopicData(
        unit=unit,
        title=spec.title,
        order=spec.order,
        body=replace_figure_names(spec.body or "", numbers),
        status=Topic.Status.DRAFT,
        questions=[
            QuestionData(
                replace_figure_names(q.question, numbers),
                replace_figure_names(q.answer or "", numbers),
            )
            for q in spec.questions
        ],
    )


def _upload_figures(topic: Topic, spec: TopicSpec, plan: Plan, result: Result) -> dict[str, int]:
    """テーマの図をアップロードし、名前 → 図の番号 を返す。足りない図は飛ばす（名前のまま残る）。"""
    numbers = {}
    for figure in spec.figures or []:
        figure_file = plan.figure_files.get(figure.name)
        if figure_file is None:
            continue
        with figure_file.path.open("rb") as handle:
            image = TopicImage.objects.create(
                topic=topic, file=File(handle, name=f"upload{figure_file.suffix}"), alt=figure.alt
            )
        result.uploaded.append(image.file.name)
        numbers[figure.name] = image.pk
    return numbers


def apply_plan(plan: Plan) -> Result:
    """予定どおりに書き込む。途中で失敗したら DB の変更を取り消し、アップロードした図も消す。"""
    result = Result()
    old_images: list[int] = []
    try:
        with transaction.atomic():
            _write(plan, result, old_images)
    except BaseException:
        # DB は元に戻るが、置き場に上げたファイルは残るので消す
        storage = TopicImage._meta.get_field("file").storage
        for name in result.uploaded:
            try:
                storage.delete(name)
            except Exception:
                logger.warning("アップロードした図を消せませんでした: %s", name)
        raise

    # 置き換えたテーマの古い図を消す（ファイルも消える）。書き込みが済んでから消すので、
    # 書き込みが途中で失敗したときは古い図が残る
    for image in TopicImage.objects.filter(pk__in=old_images):
        try:
            image.delete()
        except Exception:
            result.leftover_images.append(image.pk)
    return result


def _write(plan: Plan, result: Result, old_images: list[int]) -> None:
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

    for item in plan.topics:
        if item.action not in WRITES:
            continue
        unit = units[item.spec.unit.order]
        if item.topic is not None:
            old_images += item.topic.images.values_list("pk", flat=True)
        topic = save_topic(_topic_data(item.spec, unit, {}), topic=item.topic)
        numbers = _upload_figures(topic, item.spec, plan, result)
        if numbers:
            # 図の番号は、テーマを作ってアップロードしたあとに決まるので、もう一度保存する
            topic = save_topic(_topic_data(item.spec, unit, numbers), topic=topic)
        (result.created if item.action == Action.CREATE else result.updated).append(topic)
