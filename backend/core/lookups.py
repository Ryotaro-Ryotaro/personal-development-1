"""検索用のルックアップ。

Django の icontains は PostgreSQL で `UPPER(列) LIKE UPPER('%語%')` になり、
列に張った pg_trgm の GIN インデックスを使えない。`列 ILIKE '%語%'` にすると使える。
"""

from django.db.models import CharField, Lookup, TextField


class TrigramContains(Lookup):
    """部分一致（大文字・小文字を区別しない）。`title__trgm_contains="行列"` のように使う。"""

    lookup_name = "trgm_contains"

    def process_rhs(self, compiler, connection):
        rhs, params = super().process_rhs(compiler, connection)
        # % と _ と \ は文字そのものとして探す
        return rhs, [f"%{connection.ops.prep_for_like_query(p)}%" for p in params]

    def as_sql(self, compiler, connection):
        lhs, lhs_params = self.process_lhs(compiler, connection)
        rhs, rhs_params = self.process_rhs(compiler, connection)
        return f"{lhs} ILIKE {rhs}", [*lhs_params, *rhs_params]


def register() -> None:
    CharField.register_lookup(TrigramContains)
    TextField.register_lookup(TrigramContains)
