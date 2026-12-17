from django.contrib.postgres.operations import TrigramExtension
from django.db import migrations


class Migration(migrations.Migration):
    """検索の部分一致に使う pg_trgm を有効にする（公式の postgres イメージに入っている）。"""

    dependencies = [("catalog", "0001_initial")]

    operations = [TrigramExtension()]
