"""図の画像の確かめ。編集画面のアップロードと、取り込み（import_topics）の両方で使う。"""

from django.core.exceptions import ValidationError
from PIL import Image

MAX_IMAGE_SIZE = 5 * 1024 * 1024
# Pillow が読み取った形式 → 保存するときの拡張子。SVG は受け付けない
IMAGE_FORMATS = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp"}


def check_image(file) -> str:
    """PNG、JPEG、WebP の 1 枚 5MB までか確かめ、保存する拡張子を返す。

    使えなければ ValidationError。
    """
    if file.size > MAX_IMAGE_SIZE:
        raise ValidationError("画像は 1 枚 5MB までです。")
    try:
        # 拡張子ではなく中身で確かめる（拡張子だけ .png の別のファイルを通さない）
        with Image.open(file) as image:
            image_format = image.format
            image.verify()
    except Exception as error:  # Pillow は壊れた画像でいろいろな例外を出す
        raise ValidationError(
            "画像として読み込めません。PNG、JPEG、WebP の画像を選んでください。"
        ) from error
    if image_format not in IMAGE_FORMATS:
        raise ValidationError("PNG、JPEG、WebP の画像だけ使えます。")
    file.seek(0)
    return IMAGE_FORMATS[image_format]
