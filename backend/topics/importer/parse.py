"""取り込み用のテキストファイル（@@ の区切りの行の形）を読む。DB には触らない。

ファイルの形は docs/content-guide.md の 5 章。1 ファイル = 1 教科。
誤りはすべて集めてから、まとめて ImportFileError で出す
（1 つでも誤りがあれば何も書き込まないため）。
"""

import re
from dataclasses import dataclass, field

from django.core.exceptions import ValidationError

from catalog.models import Subject, kana_validator

from ..services import NEEDS_CHECK_MARK

_COLON = "[:：]"
_UNIT = re.compile(rf"^単元\s*(?P<n>\d+)\s*{_COLON}\s*(?P<title>.+)$")
_TOPIC = re.compile(rf"^テーマ\s*(?P<n>\d+)\s*{_COLON}\s*(?P<title>.+)$")
_QUESTION = re.compile(r"^問題\s*(?P<n>\d+)$")
_ANSWER = re.compile(r"^答え\s*(?P<n>\d+)$")
# チャットの出力のコードブロックの囲み（````text など）。中身だけを貼る決まり
_FENCE = re.compile(r"^````")
# 本文や確認問題に埋め込んだ図（![説明](image:名前)）
FIGURE_REF = re.compile(r"!\[[^\]]*\]\(image:(?P<name>[^)\s]*)\)")
_FIGURE_NAME = re.compile(r"^[^\s|()\[\]]+$")

_SUBJECT_KEYS = ("教科名", "読みがな", "回生", "学期", "分野")
_TOPIC_META_KEYS = ("目安の時間", "資料の範囲")
_TERMS = {label: value for value, label in Subject.Term.choices}


@dataclass
class Problem:
    line: int
    message: str

    def __str__(self) -> str:
        return f"{self.line} 行目: {self.message}"


class ImportFileError(Exception):
    def __init__(self, problems: list[Problem]):
        super().__init__(f"誤りが {len(problems)} 個あります")
        self.problems = sorted(problems, key=lambda p: p.line)


@dataclass
class SubjectSpec:
    name: str
    name_kana: str
    year_level: int
    term: str
    field_name: str
    line: int


@dataclass
class UnitSpec:
    order: int
    title: str
    line: int


@dataclass
class FigureSpec:
    name: str
    alt: str
    location: str
    line: int


@dataclass
class QuestionSpec:
    question: str
    line: int
    answer: str | None = None
    answer_line: int = 0


@dataclass
class TopicSpec:
    unit: UnitSpec
    order: int
    title: str
    line: int
    meta: dict[str, str] = field(default_factory=dict)
    body: str | None = None
    body_line: int = 0
    questions: list[QuestionSpec] = field(default_factory=list)
    figures: list[FigureSpec] | None = None

    def texts(self) -> list[tuple[str, int, str]]:
        """（どこか、ファイルの何行目から始まるか、中身）の一覧。数式や図の確かめに使う。"""
        texts = [("本文", self.body_line, self.body or "")]
        for i, q in enumerate(self.questions, start=1):
            texts.append((f"問 {i} の問題", q.line, q.question))
            texts.append((f"問 {i} の解答と解説", q.answer_line, q.answer or ""))
        return texts

    @property
    def needs_check_count(self) -> int:
        return sum(text.count(NEEDS_CHECK_MARK) for _, _, text in self.texts())


@dataclass
class ImportFile:
    subject: SubjectSpec
    units: list[UnitSpec]
    topics: list[TopicSpec]
    warnings: list[Problem]


@dataclass
class _Block:
    line: int  # 区切りの行が何行目か
    header: str | None  # 「@@ 」の後ろ。区切りの行の形が違うときは None
    lines: list[str] = field(default_factory=list)

    def content(self) -> tuple[str, int]:
        """前後の空行を除いた中身と、それが何行目から始まるか。途中の空行と字下げは残す。"""
        lines = self.lines
        start = 0
        while start < len(lines) and not lines[start].strip():
            start += 1
        end = len(lines)
        while end > start and not lines[end - 1].strip():
            end -= 1
        return "\n".join(lines[start:end]), self.line + 1 + start

    def items(self) -> list[tuple[int, str]]:
        """空でない行の（行番号、中身）。"""
        return [(self.line + 1 + i, s.strip()) for i, s in enumerate(self.lines) if s.strip()]


def _split_key_value(text: str) -> tuple[str, str] | None:
    parts = re.split(_COLON, text, maxsplit=1)
    if len(parts) != 2:
        return None
    return parts[0].strip(), parts[1].strip()


def _blocks(text: str, problems: list[Problem]) -> list[_Block]:
    text = text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    blocks: list[_Block] = []
    for no, line in enumerate(text.split("\n"), start=1):
        if _FENCE.match(line):
            message = "コードブロックの囲み（````）の行が入っています。中身だけを貼ってください"
            problems.append(Problem(no, message))
            continue
        if line.startswith("@@"):
            if line.startswith("@@ ") and line[3:].strip():
                blocks.append(_Block(no, line[3:].strip()))
            else:
                message = "区切りの行は「@@ 」（@@ と半角の空白 1 つ）で始めます"
                problems.append(Problem(no, message))
                blocks.append(_Block(no, None))
        elif blocks:
            blocks[-1].lines.append(line)
        elif line.strip():
            problems.append(Problem(no, "最初の区切りの行（@@ 教科）より前に文字があります"))
    return blocks


class _Reader:
    def __init__(self) -> None:
        self.problems: list[Problem] = []
        self.warnings: list[Problem] = []
        self.subject: SubjectSpec | None = None
        self.subject_line = 0
        self.units: dict[int, UnitSpec] = {}
        self.unit: UnitSpec | None = None
        self.topics: list[TopicSpec] = []
        self.topic: TopicSpec | None = None
        self.figure_lines: dict[str, int] = {}

    def error(self, line: int, message: str) -> None:
        self.problems.append(Problem(line, message))

    def read(self, block: _Block) -> None:
        header = block.header
        if header is None:
            # 形の違う区切りの行。中身が前のブロックに混ざらないよう、ここで区切っておく
            return
        if header == "教科":
            self.read_subject(block)
        elif match := _UNIT.match(header):
            self.read_unit(block, int(match["n"]), match["title"].strip())
        elif match := _TOPIC.match(header):
            self.read_topic(block, int(match["n"]), match["title"].strip())
        elif header == "本文":
            self.read_body(block)
        elif match := _QUESTION.match(header):
            self.read_question(block, int(match["n"]))
        elif match := _ANSWER.match(header):
            self.read_answer(block, int(match["n"]))
        elif header == "図":
            self.read_figures(block)
        elif header == "メモ":
            pass  # 取り込まない
        else:
            self.error(block.line, f"知らない区切りの行です（@@ {header}）")

    def read_subject(self, block: _Block) -> None:
        if self.subject_line:
            self.error(block.line, f"@@ 教科 が 2 つあります（{self.subject_line} 行目にもある）")
            return
        if self.units:
            self.error(block.line, "@@ 教科 は、ファイルの最初（@@ 単元 より前）に書きます")
        self.subject_line = block.line
        values: dict[str, str] = {}
        for no, item in block.items():
            pair = _split_key_value(item)
            if pair is None or pair[0] not in _SUBJECT_KEYS:
                self.error(no, f"@@ 教科 に書けるのは {'・'.join(_SUBJECT_KEYS)} だけです")
            elif pair[0] in values:
                self.error(no, f"「{pair[0]}」が 2 回書かれています")
            elif NEEDS_CHECK_MARK in pair[1] or not pair[1]:
                self.error(no, f"「{pair[0]}」の値を書いてください（【要確認】は値に直す）")
            else:
                values[pair[0]] = pair[1]
        missing = [key for key in _SUBJECT_KEYS if key not in values]
        if missing:
            self.error(block.line, f"@@ 教科 に {'・'.join(missing)} がありません")
            return
        ok = True
        if len(values["教科名"]) > 50:
            ok = False
            self.error(block.line, "教科名は 50 文字までです")
        try:
            kana_validator(values["読みがな"])
            if len(values["読みがな"]) > 100:
                raise ValidationError("読みがなは 100 文字までです")
        except ValidationError as error:
            ok = False
            self.error(block.line, error.messages[0])
        if values["回生"] not in {"1", "2", "3", "4"}:
            ok = False
            self.error(block.line, "回生は 1〜4 の数字で書きます")
        if values["学期"] not in _TERMS:
            ok = False
            self.error(block.line, f"学期は {'・'.join(_TERMS)} のどれかです")
        if len(values["分野"]) > 30:
            ok = False
            self.error(block.line, "分野は 30 文字までです")
        if ok:
            self.subject = SubjectSpec(
                name=values["教科名"],
                name_kana=values["読みがな"],
                year_level=int(values["回生"]),
                term=_TERMS[values["学期"]],
                field_name=values["分野"],
                line=block.line,
            )

    def read_unit(self, block: _Block, order: int, title: str) -> None:
        self.topic = None
        if not self.subject_line:
            self.error(block.line, "@@ 単元 より前に @@ 教科 を書きます")
        for no, _ in block.items():
            self.error(no, "@@ 単元 の後ろには何も書きません（すぐ次に @@ テーマ を書く）")
        if len(title) > 100:
            self.error(block.line, "単元名は 100 文字までです")
        same_order = self.units.get(order)
        same_title = next((u for u in self.units.values() if u.title == title), None)
        if same_order and same_order.title != title:
            self.error(block.line, f"単元 {order} の名前が {same_order.line} 行目と違います")
        elif same_title and same_title.order != order:
            self.error(block.line, f"単元「{title}」の番号が {same_title.line} 行目と違います")
        self.unit = same_order or same_title or UnitSpec(order, title, block.line)
        self.units.setdefault(self.unit.order, self.unit)

    def read_topic(self, block: _Block, order: int, title: str) -> None:
        if self.unit is None:
            self.error(block.line, "@@ テーマ より前に @@ 単元 を書きます")
            # 続く @@ 本文 などで同じ誤りを重ねて出さないよう、仮のテーマで読み進める
            self.topic = TopicSpec(UnitSpec(0, "", 0), order, title, block.line)
            return
        topic = TopicSpec(self.unit, order, title, block.line)
        self.topic = topic
        if len(title) > 100:
            self.error(block.line, "テーマ名は 100 文字までです")
        for other in self.topics:
            if other.unit is self.unit and other.order == order:
                self.error(block.line, f"テーマ {order} が {other.line} 行目と重なっています")
            elif other.unit is self.unit and other.title == title:
                self.error(block.line, f"テーマ「{title}」が {other.line} 行目と重なっています")
        for no, item in block.items():
            pair = _split_key_value(item)
            if pair is None or pair[0] not in _TOPIC_META_KEYS:
                message = "テーマの見出しの後ろの知らない行は取り込みません"
                self.warnings.append(Problem(no, message))
            else:
                topic.meta[pair[0]] = pair[1]
        self.topics.append(topic)

    def current_topic(self, block: _Block, what: str) -> TopicSpec | None:
        if self.topic is None:
            self.error(block.line, f"{what} より前に @@ テーマ を書きます")
        return self.topic

    def read_body(self, block: _Block) -> None:
        topic = self.current_topic(block, "@@ 本文")
        if topic is None:
            return
        if topic.body is not None:
            self.error(block.line, f"テーマ「{topic.title}」の @@ 本文 が 2 つあります")
            return
        body, line = block.content()
        if not body:
            self.error(block.line, "本文が空です")
        topic.body, topic.body_line = body, line

    def read_question(self, block: _Block, number: int) -> None:
        topic = self.current_topic(block, f"@@ 問題 {number}")
        if topic is None:
            return
        questions = topic.questions
        if questions and questions[-1].answer is None:
            self.error(block.line, f"問題 {len(questions)} の答え（@@ 答え）がありません")
        if number != len(questions) + 1:
            self.error(block.line, f"ここは @@ 問題 {len(questions) + 1} のはずです")
        text, line = block.content()
        if not text:
            self.error(block.line, f"問題 {number} が空です")
        questions.append(QuestionSpec(text, line))

    def read_answer(self, block: _Block, number: int) -> None:
        topic = self.current_topic(block, f"@@ 答え {number}")
        if topic is None:
            return
        questions = topic.questions
        if not questions or questions[-1].answer is not None or number != len(questions):
            self.error(block.line, f"@@ 答え {number} の前に @@ 問題 {number} を書きます")
            return
        text, line = block.content()
        if not text:
            self.error(block.line, f"答え {number} が空です")
        questions[-1].answer, questions[-1].answer_line = text, line

    def read_figures(self, block: _Block) -> None:
        topic = self.current_topic(block, "@@ 図")
        if topic is None:
            return
        if topic.figures is not None:
            self.error(block.line, "このテーマの @@ 図 が 2 つあります")
            return
        topic.figures = []
        for no, item in block.items():
            parts = [part.strip() for part in item.split("|", 2)]
            if len(parts) != 3:
                self.error(no, "図は「名前 | 説明 | 資料の場所」の形で 1 行に 1 つ書きます")
                continue
            name, alt, location = parts
            if not _FIGURE_NAME.match(name) or name.isdigit():
                self.error(no, f"図の名前「{name}」は使えません（例: u1t2-fig1）")
            elif name in self.figure_lines:
                self.error(no, f"図の名前 {name} が {self.figure_lines[name]} 行目と重なっています")
            if not alt or len(alt) > 100:
                self.error(no, "図の説明は 1〜100 文字で書きます")
            self.figure_lines.setdefault(name, no)
            topic.figures.append(FigureSpec(name, alt, location, no))

    def finish(self) -> None:
        if not self.subject_line:
            self.error(1, "@@ 教科 がありません")
        if not self.topics and self.subject_line:
            self.error(self.subject_line, "テーマ（@@ テーマ）が 1 つもありません")
        for topic in self.topics:
            self.check_topic(topic)

    def check_topic(self, topic: TopicSpec) -> None:
        if topic.body is None:
            self.error(topic.line, f"テーマ「{topic.title}」に @@ 本文 がありません")
        if topic.questions and topic.questions[-1].answer is None:
            last = topic.questions[-1]
            self.error(last.line, f"問題 {len(topic.questions)} の答え（@@ 答え）がありません")
        if not 2 <= len(topic.questions) <= 5:
            self.warnings.append(
                Problem(topic.line, f"確認問題が {len(topic.questions)} 問です（2〜5 問がよい）")
            )
        names = {figure.name for figure in topic.figures or []}
        used: set[str] = set()
        for where, start, text in topic.texts():
            for match in FIGURE_REF.finditer(text):
                name = match["name"]
                line = start + text.count("\n", 0, match.start())
                used.add(name)
                if name.isdigit():
                    self.error(line, f"{where}: 図は番号ではなく名前で書きます（image:{name}）")
                elif name not in names:
                    self.error(line, f"{where}: 図 image:{name} がこのテーマの @@ 図 にありません")
        for figure in topic.figures or []:
            if figure.name not in used:
                self.warnings.append(
                    Problem(figure.line, f"図 {figure.name} は本文にも確認問題にも出てきません")
                )


def parse(text: str) -> ImportFile:
    """ファイルの中身を読む。誤りがあれば ImportFileError（誤りの一覧つき）。"""
    reader = _Reader()
    blocks = _blocks(text, reader.problems)
    for block in blocks:
        reader.read(block)
    reader.finish()
    if reader.problems or reader.subject is None:
        raise ImportFileError(reader.problems)
    return ImportFile(
        subject=reader.subject,
        units=sorted(reader.units.values(), key=lambda u: u.order),
        topics=reader.topics,
        warnings=sorted(reader.warnings, key=lambda p: p.line),
    )
