"""授業資料から書き起こしたテーマを、下書きとして取り込む（ファイルの形は docs/content-guide.md）。

使い方（backend/ で）:
    uv run python manage.py import_topics ~/studia-materials/線形代数学.txt --dry-run

図は、ファイルと同じフォルダの「図の名前.png」などをアップロードする。
本番に取り込むときは DJANGO_SETTINGS_MODULE=config.settings.remote を付ける
（docs/setup.md の 7-6）。
"""

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from topics.importer.apply import ACTION_LABELS, WRITES, Plan, apply_plan, make_plan
from topics.importer.parse import ImportFile, ImportFileError, parse


class Command(BaseCommand):
    help = "書き起こしたテーマ（@@ の形のテキストファイル）を、下書きとして取り込む。公開はしない。"

    def add_arguments(self, parser):
        parser.add_argument(
            "file", type=Path, help="取り込むテキストファイル（リポジトリの外に置く）"
        )
        parser.add_argument(
            "--dry-run", action="store_true", help="書き込まずに、作るもの・飛ばすものを出す"
        )
        parser.add_argument(
            "--update",
            action="store_true",
            help="同じ名前の下書きがあれば、図も含めて置き換える（公開中のテーマには触らない）",
        )
        parser.add_argument(
            "--dump",
            action="store_true",
            help="DB には触らず、読み取った中身を JSON で出す（数式の確かめに使う）",
        )
        parser.add_argument(
            "--figures",
            type=Path,
            help="図のファイルを置いたフォルダ（指定しなければ、取り込むファイルと同じフォルダ）",
        )
        parser.add_argument(
            "--allow-missing-figures",
            action="store_true",
            help="図のファイルが足りなくても取り込む（image:名前 のままで、公開できない）",
        )

    def handle(self, *args, file: Path, dry_run: bool, update: bool, **options):
        figure_dir = (options["figures"] or file.expanduser().parent).expanduser().resolve()
        path = file.expanduser().resolve()
        if path.is_relative_to(Path(settings.BASE_DIR).parent.resolve()):
            # リポジトリは public。本文をリポジトリの中に置かない（CLAUDE.md）
            raise CommandError(
                "リポジトリの中のファイルは取り込みません。リポジトリの外に移してください。"
            )
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            raise CommandError(f"ファイルがありません: {path}") from None
        except UnicodeDecodeError:
            raise CommandError("ファイルを UTF-8 で保存してください。") from None

        try:
            data = parse(text)
            if options["dump"]:
                self.stdout.write(json.dumps(dump(data), ensure_ascii=False))
                return
            plan = make_plan(
                data,
                figure_dir=figure_dir,
                update=update,
                allow_missing_figures=options["allow_missing_figures"],
            )
        except ImportFileError as error:
            for problem in error.problems:
                self.stderr.write(str(problem))
            raise CommandError(
                f"誤りが {len(error.problems)} 個あります。何も書き込んでいません。"
            ) from None

        self.report(plan)
        if dry_run:
            self.stdout.write("--dry-run なので、書き込んでいません。")
            return

        result = apply_plan(plan)
        self.stdout.write(
            self.style.SUCCESS(
                f"下書きを {len(result.created)} 個作り、{len(result.updated)} 個置き換えました。"
                "公開は、編集画面で確かめてから行ってください。"
            )
        )
        for topic in result.created + result.updated:
            self.stdout.write(f"  /editor/topics/{topic.pk}  {topic.title}")
        if result.uploaded:
            self.stdout.write(f"図を {len(result.uploaded)} 枚アップロードしました。")
        if result.leftover_images:
            numbers = "、".join(str(pk) for pk in result.leftover_images)
            self.stdout.write(
                f"置き換えた古い図（番号 {numbers}）を消せませんでした。編集画面で消してください。"
            )

    def report(self, plan: Plan) -> None:
        write = self.stdout.write
        subject = plan.data.subject
        write(f"教科: {subject.name}（{'サイトにある' if plan.subject else '作る'}）")
        if plan.subject is None:
            write(f"分野: {subject.field_name}（{'サイトにある' if plan.field else '作る'}）")
        for unit_spec in plan.data.units:
            unit = plan.units[unit_spec.order]
            where = "サイトにある" if unit else "作る"
            write(f"単元 {unit_spec.order}: {unit_spec.title}（{where}）")
            for item in plan.topics:
                spec = item.spec
                if spec.unit is not unit_spec:
                    continue
                write(f"  テーマ {spec.order}: {spec.title} … {ACTION_LABELS[item.action]}")
                if item.action in WRITES:
                    count = len(spec.figures or [])
                    write(
                        f"    確認問題 {len(spec.questions)} 問・図 {count} 枚・"
                        f"【要確認】{spec.needs_check_count} 個"
                    )
        for note in plan.notes:
            write(f"知らせ: {note}")
        for warning in plan.data.warnings:
            write(f"知らせ: {warning}")
        write(f"図のファイル: {len(plan.figure_files)} 枚をアップロードする")
        if plan.missing_figures:
            write(
                f"図のファイルが足りないので、名前のまま取り込む: {'、'.join(plan.missing_figures)}"
                "（image:名前 が残ったテーマは公開できない。編集画面でアップロードして直す）"
            )


def dump(data: ImportFile) -> dict:
    """--dump の中身。行番号は、ファイルの何行目から始まるか（数式のエラーの場所を出すため）。"""
    return {
        "topics": [
            {
                "unit": topic.unit.order,
                "unit_title": topic.unit.title,
                "order": topic.order,
                "title": topic.title,
                "texts": [{"where": "タイトル", "line": topic.line, "text": topic.title}]
                + [
                    {"where": where, "line": line, "text": text}
                    for where, line, text in topic.texts()
                ],
            }
            for topic in data.topics
        ],
        "warnings": [str(warning) for warning in data.warnings],
    }
