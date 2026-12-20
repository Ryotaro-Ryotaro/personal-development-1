"""import_topics（書き起こしたテーマの取り込み）。文章はすべて自作のダミー。"""

import json
from io import StringIO
from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import CommandError, call_command
from PIL import Image

from catalog.models import Field, Subject, Unit
from catalog.tests.factories import SubjectFactory, UnitFactory
from topics.importer.parse import ImportFileError, parse
from topics.models import Topic, TopicImage

from .factories import CheckQuestionFactory, TopicFactory

SAMPLE = """\
@@ 教科
教科名: 線形代数学
読みがな: せんけいだいすうがく
回生: 1
学期: 後期
分野: 数学

@@ 単元 1: 方程式の基本
@@ テーマ 1: 一次方程式の解き方
目安の時間: 30
資料の範囲: 第1回.pdf p.1-4

@@ 本文
## 考え方

一次方程式 $ax + b = 0$ は、両辺から $b$ を引いて $a$ で割る。

![交点のグラフ](image:u1t1-fig1)


@@ 問題 1
$3x - 6 = 0$ を解け。

@@ 答え 1
$x = 2$。

@@ 問題 2
$5x + 10 = 0$ を解け。

@@ 答え 2
$x = -2$。

@@ 図
u1t1-fig1 | 交点のグラフ | 第1回.pdf p.3 右上

@@ メモ
| 問 | 難易度 | もと |
| 1 | 基礎 | 独自 |

@@ 単元 1: 方程式の基本
@@ テーマ 2: 二次方程式
@@ 本文
解の公式を使う。【要確認: 係数】

@@ 問題 1
$x^2 - 5x + 6 = 0$ を解け。

@@ 答え 1
$x = 2, 3$。

@@ 問題 2
$x^2 = 4$ を解け。

@@ 答え 2
$x = \\pm 2$。
"""


def line_of(text: str, needle: str) -> int:
    return text.split("\n").index(needle) + 1


class TestParse:
    def test_reads_subject_units_and_topics(self):
        data = parse(SAMPLE)

        assert (data.subject.name, data.subject.year_level, data.subject.term) == (
            "線形代数学",
            1,
            "second",
        )
        assert [(u.order, u.title) for u in data.units] == [(1, "方程式の基本")]
        first, second = data.topics
        assert first.unit is second.unit  # 同じ単元の区切りは 1 つにまとめる
        assert first.meta == {"目安の時間": "30", "資料の範囲": "第1回.pdf p.1-4"}
        assert first.body.startswith("## 考え方")
        assert first.body.endswith("(image:u1t1-fig1)")  # 前後の空行は取り除く
        assert first.body_line == line_of(SAMPLE, "## 考え方")
        assert [(q.question, q.answer) for q in first.questions] == [
            ("$3x - 6 = 0$ を解け。", "$x = 2$。"),
            ("$5x + 10 = 0$ を解け。", "$x = -2$。"),
        ]
        assert [(f.name, f.alt) for f in first.figures] == [("u1t1-fig1", "交点のグラフ")]
        assert second.questions[1].answer == "$x = \\pm 2$。"  # バックスラッシュはそのまま
        assert (first.needs_check_count, second.needs_check_count) == (0, 1)
        assert data.warnings == []

    def test_accepts_bom_and_crlf(self):
        data = parse("\ufeff" + SAMPLE.replace("\n", "\r\n"))

        assert data.topics[0].questions[0].answer == "$x = 2$。"

    def test_questions_after_a_split_continue_the_topic(self):
        # チャットが 2 回に分けて出したとき、2 回目は @@ 問題 1 から始まる
        text = SAMPLE.replace("@@ 問題 1\n$3x", "\n\n@@ 問題 1\n$3x")

        assert len(parse(text).topics[0].questions) == 2

    @pytest.mark.parametrize(
        ("old", "new", "message", "at"),
        [
            ("@@ 教科", "````text\n@@ 教科", "コードブロックの囲み", "````text"),
            ("回生: 1", "回生: 【要確認】", "「回生」の値を書いてください", "回生: 【要確認】"),
            ("読みがな: せんけいだいすうがく", "読みがな: センケイ", "ひらがな", "@@ 教科"),
            ("学期: 後期", "学期: 冬", "学期は", "@@ 教科"),
            (
                "@@ 単元 1: 方程式の基本\n@@ テーマ 2",
                "@@ 単元 1: 別の名前\n@@ テーマ 2",
                "単元 1 の名前",
                "@@ 単元 1: 別の名前",
            ),
            (
                "@@ テーマ 2: 二次方程式",
                "@@ テーマ 2: 一次方程式の解き方",
                "重なっています",
                "@@ テーマ 2: 一次方程式の解き方",
            ),
            ("@@ 答え 1\n$x = 2$", "@@ 答え 2\n$x = 2$", "@@ 問題 2 を書きます", "@@ 答え 2"),
            ("@@ メモ", "@@ めも", "知らない区切りの行", "@@ めも"),
            ("@@ メモ", "@@メモ", "区切りの行は", "@@メモ"),
            (
                "(image:u1t1-fig1)",
                "(image:u1t1-fig9)",
                "@@ 図 にありません",
                "![交点のグラフ](image:u1t1-fig9)",
            ),
            ("(image:u1t1-fig1)", "(image:12)", "番号ではなく名前", "![交点のグラフ](image:12)"),
            (
                "u1t1-fig1 | 交点のグラフ | 第1回.pdf p.3 右上",
                "u1t1-fig1 交点",
                "名前 | 説明",
                "u1t1-fig1 交点",
            ),
        ],
    )
    def test_reports_problems_with_line_numbers(self, old, new, message, at):
        text = SAMPLE.replace(old, new, 1)

        with pytest.raises(ImportFileError) as error:
            parse(text)

        problem = next(p for p in error.value.problems if message in p.message)
        assert problem.line == line_of(text, at)

    def test_reports_all_problems_at_once(self):
        text = SAMPLE.replace("学期: 後期", "学期: 冬").replace("@@ メモ", "@@ めも")

        with pytest.raises(ImportFileError) as error:
            parse(text)

        assert len(error.value.problems) == 2

    @pytest.mark.parametrize(
        ("text", "message"),
        [
            ("@@ 単元 1: 方程式\n@@ テーマ 1: 一次\n@@ 本文\n本文", "@@ 教科 がありません"),
            (SAMPLE.split("@@ 単元")[0], "テーマ（@@ テーマ）が 1 つもありません"),
            (SAMPLE.replace("@@ 本文\n解の公式", "解の公式"), "@@ 本文 がありません"),
            (SAMPLE.rsplit("@@ 答え 2", 1)[0], "問題 2 の答え"),
        ],
    )
    def test_reports_missing_parts(self, text, message):
        with pytest.raises(ImportFileError) as error:
            parse(text)

        assert any(message in p.message for p in error.value.problems)

    def test_warns_but_reads(self):
        text = SAMPLE.replace("目安の時間: 30", "目安の時間: 30\n担当: だれか").replace(
            "![交点のグラフ](image:u1t1-fig1)", ""
        )
        text = text.rsplit("@@ 問題 2", 1)[0]

        data = parse(text)

        messages = [w.message for w in data.warnings]
        assert "テーマの見出しの後ろの知らない行は取り込みません" in messages
        assert "図 u1t1-fig1 は本文にも確認問題にも出てきません" in messages
        assert "確認問題が 1 問です（2〜5 問がよい）" in messages


def write_png(path: Path) -> Path:
    Image.new("RGB", (8, 8), "white").save(path, format="PNG")
    return path


@pytest.fixture
def import_file(tmp_path):
    """取り込むファイルと、その図（u1t1-fig1.png）を同じフォルダに置く。"""

    def _write(text: str = SAMPLE, figure: bool = True) -> Path:
        path = tmp_path / "線形代数学.txt"
        path.write_text(text, encoding="utf-8")
        if figure:
            write_png(tmp_path / "u1t1-fig1.png")
        return path

    return _write


def stored_files() -> list[Path]:
    return [p for p in Path(settings.MEDIA_ROOT).rglob("*") if p.is_file()]


def run(path: Path, *args: str) -> str:
    out = StringIO()
    call_command("import_topics", str(path), *args, stdout=out, stderr=StringIO())
    return out.getvalue()


def test_dump_outputs_texts_with_line_numbers(import_file):
    output = run(import_file(), "--dump")

    dumped = json.loads(output)
    first = dumped["topics"][0]
    assert (first["unit"], first["order"], first["title"]) == (1, 1, "一次方程式の解き方")
    body = next(t for t in first["texts"] if t["where"] == "本文")
    assert body["line"] == line_of(SAMPLE, "## 考え方")
    assert [t["where"] for t in first["texts"]] == [
        "タイトル",
        "本文",
        "問 1 の問題",
        "問 1 の解答と解説",
        "問 2 の問題",
        "問 2 の解答と解説",
    ]


@pytest.mark.django_db
class TestImportCommand:
    def test_creates_everything_as_drafts(self, import_file):
        output = run(import_file())

        subject = Subject.objects.get(name="線形代数学")
        assert (subject.name_kana, subject.term, subject.field.name) == (
            "せんけいだいすうがく",
            Subject.Term.SECOND,
            "数学",
        )
        unit = Unit.objects.get(subject=subject)
        topics = list(unit.topics.order_by("order"))
        assert [(t.title, t.order, t.status) for t in topics] == [
            ("一次方程式の解き方", 1, Topic.Status.DRAFT),
            ("二次方程式", 2, Topic.Status.DRAFT),
        ]
        assert topics[0].published_at is None
        assert list(topics[0].questions.values_list("order", "answer")) == [
            (1, "$x = 2$。"),
            (2, "$x = -2$。"),
        ]
        image = TopicImage.objects.get(topic=topics[0])
        assert image.alt == "交点のグラフ"
        assert topics[0].body.endswith(f"![交点のグラフ](image:{image.pk})")
        assert len(stored_files()) == 1
        assert "下書きを 2 個作り、0 個置き換えました" in output
        assert "図を 1 枚アップロードしました" in output
        assert f"/editor/topics/{topics[0].pk}" in output
        assert "【要確認】1 個" in output

    def test_dry_run_writes_nothing(self, import_file):
        output = run(import_file(), "--dry-run")

        assert "テーマ 1: 一次方程式の解き方 … 下書きで作る" in output
        assert not Subject.objects.exists()
        assert not Field.objects.exists()
        assert stored_files() == []

    def test_reuses_existing_subject_and_unit_without_changing_them(self, import_file):
        subject = SubjectFactory(name="線形代数学", name_kana="せんけい")
        unit = UnitFactory(subject=subject, title="方程式の基本", order=3)

        output = run(import_file())

        subject.refresh_from_db()
        unit.refresh_from_db()
        assert subject.name_kana == "せんけい"
        assert unit.order == 3
        assert unit.topics.count() == 2
        assert Subject.objects.count() == 1
        assert "読みがな・分野がファイルと違います" in output
        assert "サイトでは 3、ファイルでは 1" in output

    def test_skips_existing_topics_and_updates_only_drafts(self, import_file):
        unit = UnitFactory(subject=SubjectFactory(name="線形代数学"), title="方程式の基本")
        draft = TopicFactory(unit=unit, title="一次方程式の解き方", body="古い", draft=True)
        CheckQuestionFactory(topic=draft, question="古い問題")
        published = TopicFactory(unit=unit, title="二次方程式", body="公開中")

        skipped = run(import_file())
        draft.refresh_from_db()
        assert draft.body == "古い"
        assert "飛ばす（同じ名前の下書きがある" in skipped

        run(import_file(), "--update")
        draft.refresh_from_db()
        published.refresh_from_db()
        assert draft.body.startswith("## 考え方")
        assert list(draft.questions.values_list("question", flat=True)) == [
            "$3x - 6 = 0$ を解け。",
            "$5x + 10 = 0$ を解け。",
        ]
        assert draft.status == Topic.Status.DRAFT
        assert published.body == "公開中"
        assert unit.topics.count() == 2

    def test_problems_stop_everything(self, import_file):
        with pytest.raises(CommandError, match="誤りが 1 個あります"):
            run(import_file(SAMPLE.replace("@@ メモ", "@@ めも")))

        assert not Subject.objects.exists()

    def test_failure_while_writing_rolls_back(self, import_file, monkeypatch):
        from topics.importer import apply

        calls = []
        original = apply.save_topic

        def fail_second(*args, **kwargs):
            calls.append(1)
            if len(calls) == 2:
                raise RuntimeError("書き込みの途中の失敗")
            return original(*args, **kwargs)

        monkeypatch.setattr(apply, "save_topic", fail_second)

        with pytest.raises(RuntimeError):
            run(import_file())

        assert not Subject.objects.exists()
        assert not Topic.objects.exists()
        # 2 回目の save_topic は図をアップロードしたあと。上げた図も消えている
        assert not TopicImage.objects.exists()
        assert stored_files() == []

    def test_two_subjects_with_the_same_name_stop(self, import_file):
        SubjectFactory(name="線形代数学")
        SubjectFactory(name="線形代数学")

        with pytest.raises(CommandError):
            run(import_file())

        assert not Topic.objects.exists()

    def test_refuses_files_inside_the_repository(self):
        inside = Path(settings.BASE_DIR) / "pyproject.toml"

        with pytest.raises(CommandError, match="リポジトリの中"):
            run(inside)


@pytest.mark.django_db
class TestImportFigures:
    def test_missing_figure_stops(self, import_file):
        with pytest.raises(CommandError, match="誤りが 1 個あります"):
            run(import_file(figure=False))

        assert not Topic.objects.exists()

    def test_allow_missing_figures_keeps_the_name(self, import_file):
        output = run(import_file(figure=False), "--allow-missing-figures")

        topic = Topic.objects.get(title="一次方程式の解き方")
        assert topic.body.endswith("(image:u1t1-fig1)")
        assert not topic.images.exists()
        assert "名前のまま取り込む: u1t1-fig1" in output

    def test_figures_from_another_folder(self, import_file, tmp_path):
        folder = tmp_path / "zu"
        folder.mkdir()
        write_png(folder / "u1t1-fig1.png")

        run(import_file(figure=False), "--figures", str(folder))

        assert TopicImage.objects.count() == 1

    def test_broken_image_stops(self, import_file, tmp_path):
        path = import_file(figure=False)
        (tmp_path / "u1t1-fig1.png").write_text("画像ではない", encoding="utf-8")

        with pytest.raises(CommandError):
            run(path)

        assert not Topic.objects.exists()

    def test_two_files_with_the_same_name_stop(self, import_file, tmp_path):
        path = import_file()
        write_png(tmp_path / "u1t1-fig1.webp")

        with pytest.raises(CommandError):
            run(path)

    def test_update_replaces_figures(self, import_file):
        path = import_file()
        run(path)
        old = TopicImage.objects.get()

        output = run(path, "--update")

        new = TopicImage.objects.get()
        assert new.pk != old.pk
        assert new.topic_id == old.topic_id
        assert new.topic.body.endswith(f"(image:{new.pk})")
        assert len(stored_files()) == 1  # 古い図のファイルも消えている
        assert "下書きを 0 個作り、2 個置き換えました" in output
