"""画面（React）の入口と、見つからないときの応答。"""

from functools import cache
from pathlib import Path

from django.conf import settings
from django.http import HttpResponse, HttpResponseNotFound, JsonResponse
from django.views.defaults import page_not_found


@cache
def _read_index(path: Path) -> bytes | None:
    return path.read_bytes() if path.is_file() else None


def spa_index(request, *args, **kwargs):
    """React の画面の index.html を返す。

    /topics/12 などの URL は、画面の中（React Router）で切り替える。

    本番では Django が API と画面の両方を配るので、画面と API が同じ URL になる（decisions/0012）。
    開発中は Vite（localhost:5173）が画面を配るので、ふだんは使わない。
    """
    root = getattr(settings, "WHITENOISE_ROOT", None)
    content = _read_index(Path(root) / "index.html") if root else None
    if content is None:
        return HttpResponseNotFound(
            "画面のファイルがありません。frontend/ で npm run build を実行してください。",
            content_type="text/plain; charset=utf-8",
        )
    response = HttpResponse(content, content_type="text/html; charset=utf-8")
    # 新しい版を出したら、すぐに新しい画面を読み込ませる
    response["Cache-Control"] = "no-cache"
    return response


def not_found(request, exception=None):
    """API の URL が見つからないときは JSON で返す。

    HTML で返すと、画面が「サーバーの起動中」と見誤るため（api/waking.ts）。
    """
    if request.path.startswith("/api/"):
        return JsonResponse({"detail": "見つかりません。"}, status=404)
    return page_not_found(request, exception)
