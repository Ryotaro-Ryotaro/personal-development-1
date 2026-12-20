"""授業資料から書き起こしたテーマを、下書きとして取り込む（ファイルの形は docs/content-guide.md）。

使い方（backend/ で）:
    uv run python manage.py import_topics ~/studia-materials/線形代数学.txt --dry-run
"""

from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from topics.importer.apply import ACTION_LABELS, Action, Plan, apply_plan, make_plan
from topics.importer.parse import ImportFileError, parse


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
            help="同じ名前の下書きがあれば置き換える（公開中のテーマには触らない）",
        )

    def handle(self, *args, file: Path, dry_run: bool, update: bool, **options):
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
            plan = make_plan(parse(text), update=update)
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

    def report(self, plan: Plan) -> None:
        write = self.stdout.write
        subject = plan.data.subject
        write(f"教科: {subject.name}（{'サイトにある' if plan.subject else '作る'}）")
        if plan.subject is None:
            write(f"分野: {subject.field_name}（{'サイトにある' if plan.field else '作る'}）")
        figures = 0
        for unit_spec in plan.data.units:
            unit = plan.units[unit_spec.order]
            where = "サイトにある" if unit else "作る"
            write(f"単元 {unit_spec.order}: {unit_spec.title}（{where}）")
            for item in plan.topics:
                spec = item.spec
                if spec.unit is not unit_spec:
                    continue
                write(f"  テーマ {spec.order}: {spec.title} … {ACTION_LABELS[item.action]}")
                if item.action in (Action.CREATE, Action.UPDATE):
                    count = len(spec.figures or [])
                    figures += count
                    write(
                        f"    確認問題 {len(spec.questions)} 問・図 {count} 枚・"
                        f"【要確認】{spec.needs_check_count} 個"
                    )
        for note in plan.notes:
            write(f"知らせ: {note}")
        for warning in plan.data.warnings:
            write(f"知らせ: {warning}")
        if figures:
            write(
                f"図 {figures} 枚は取り込みません。編集画面でアップロードし、"
                "image:名前 を image:番号 に直すまで公開できません。"
            )
