"""Studia のアイコンを作る（frontend/public/ に書き出す）。

開発者が用意した画像（白い角丸の地に、2x2 の四角。左上から黒・明るいグレー・グレー・濃いグレー）の
寸法と色を読み取り、どの大きさでもにじまないよう図形として描き直したもの（docs/decisions/0011）。

使い方（リポジトリ直下で。Pillow はバックエンドに入っている）:
    uv run --project backend python frontend/scripts/make_icons.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

PUBLIC = Path(__file__).resolve().parent.parent / "public"
UNIT = 1024  # 図形は 1024 x 1024 の座標で決める
TILE_RADIUS = 224  # 白い角丸の地の角の丸み
SQUARE = 220  # 四角の一辺
GAP = 60  # 四角の間
SQUARE_RADIUS = 16
START = (UNIT - (SQUARE * 2 + GAP)) // 2  # 四角の並びを真ん中に置く
COLORS = ["#101010", "#c3c3c3", "#b6b6b6", "#535353"]  # 左上、右上、左下、右下
BORDER = "#e0e0e0"  # --gray-2（白い背景の上でも地の形が分かるように）


def squares():
    """4 つの四角の (x, y, 色)。"""
    for i, color in enumerate(COLORS):
        col, row = i % 2, i // 2
        yield START + col * (SQUARE + GAP), START + row * (SQUARE + GAP), color


def draw(size: int, *, full_bleed: bool) -> Image.Image:
    """full_bleed: 白で全面を塗る（スマホが角を丸めたり形に切り抜いたりする用）。
    そうでなければ、透明の上に白い角丸の地を置く。"""
    scale = 4  # 4 倍で描いてから縮め、縁をなめらかにする
    big = size * scale
    k = big / UNIT
    image = Image.new("RGBA", (big, big), (255, 255, 255, 255 if full_bleed else 0))
    pen = ImageDraw.Draw(image)
    if not full_bleed:
        inset = round(16 * k)
        pen.rounded_rectangle(
            (inset, inset, big - inset, big - inset),
            radius=round(TILE_RADIUS * k),
            fill="#ffffff",
            outline=BORDER,
            width=max(1, round(16 * k)),
        )
    for x, y, color in squares():
        pen.rounded_rectangle(
            (round(x * k), round(y * k), round((x + SQUARE) * k), round((y + SQUARE) * k)),
            radius=round(SQUARE_RADIUS * k),
            fill=color,
        )
    return image.resize((size, size), Image.Resampling.LANCZOS)


def svg() -> str:
    rects = "\n".join(
        f'  <rect x="{x}" y="{y}" width="{SQUARE}" height="{SQUARE}" rx="{SQUARE_RADIUS}" fill="{c}"/>'
        for x, y, c in squares()
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {UNIT} {UNIT}">\n'
        f'  <rect x="24" y="24" width="{UNIT - 48}" height="{UNIT - 48}" rx="{TILE_RADIUS}" '
        f'fill="#ffffff" stroke="{BORDER}" stroke-width="32"/>\n'
        f"{rects}\n</svg>\n"
    )


def main() -> None:
    (PUBLIC / "favicon.svg").write_text(svg(), encoding="utf-8")
    draw(192, full_bleed=False).save(PUBLIC / "pwa-192x192.png", optimize=True)
    draw(512, full_bleed=False).save(PUBLIC / "pwa-512x512.png", optimize=True)
    # 形に切り抜かれても四角が欠けないよう、白で全面を塗る（四角は中央の 49% に収まっている）
    draw(512, full_bleed=True).save(PUBLIC / "maskable-icon-512x512.png", optimize=True)
    # iPhone は透明な所を黒くするので、白で全面を塗る（角は iPhone が丸める）
    draw(180, full_bleed=True).convert("RGB").save(PUBLIC / "apple-touch-icon-180x180.png", optimize=True)
    print("icons written to", PUBLIC)


if __name__ == "__main__":
    main()
