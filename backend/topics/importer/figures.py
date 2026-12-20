"""図のファイルを探して確かめる。

アップロードしたら、本文と確認問題の image:名前 を image:番号 に置き換える。
"""

from dataclasses import dataclass
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.files import File

from ..images import check_image
from .parse import FIGURE_REF, FigureSpec, Problem

SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}


@dataclass
class FigureFile:
    path: Path
    suffix: str  # 保存するときの拡張子（ファイルの中身の形式から決める）


def find_figure_files(
    figures: list[FigureSpec], folder: Path
) -> tuple[dict[str, FigureFile], list[FigureSpec], list[Problem]]:
    """図の名前と同じ名前のファイル（u1t1-fig1.png など）を探す。

    （名前 → ファイル、見つからない図、誤り）を返す。
    画像は、編集画面のアップロードと同じ決まりで確かめる。
    """
    by_name: dict[str, list[Path]] = {}
    if folder.is_dir():
        for path in folder.iterdir():
            if path.is_file() and path.suffix.lower() in SUFFIXES:
                by_name.setdefault(path.stem, []).append(path)

    files: dict[str, FigureFile] = {}
    missing: list[FigureSpec] = []
    problems: list[Problem] = []
    for figure in figures:
        paths = by_name.get(figure.name, [])
        if not paths:
            missing.append(figure)
            continue
        if len(paths) > 1:
            names = "、".join(sorted(path.name for path in paths))
            problems.append(
                Problem(figure.line, f"図 {figure.name} のファイルが 2 つ以上あります（{names}）")
            )
            continue
        try:
            with paths[0].open("rb") as handle:
                suffix = check_image(File(handle))
        except ValidationError as error:
            problems.append(Problem(figure.line, f"{paths[0].name}: {error.messages[0]}"))
            continue
        files[figure.name] = FigureFile(paths[0], suffix)
    return files, missing, problems


def replace_figure_names(text: str, numbers: dict[str, int]) -> str:
    """![説明](image:名前) の名前を、アップロードした図の番号に置き換える。"""

    def swap(match) -> str:
        number = numbers.get(match["name"])
        if number is None:
            return match.group(0)
        whole, offset = match.group(0), match.start()
        start, end = match.start("name") - offset, match.end("name") - offset
        return f"{whole[:start]}{number}{whole[end:]}"

    return FIGURE_REF.sub(swap, text)
