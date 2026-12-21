# 本番のイメージ（Render がこのファイルからビルドする。docs/decisions/0012）
# 1. Node で React の画面をビルドする → 2. Python で Django を動かし、ビルドした画面も配る

# ---- 1. 画面のビルド ----
FROM node:24-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- 2. Django ----
FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.28 /uv /usr/local/bin/uv

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PATH="/app/.venv/bin:$PATH" \
    DJANGO_SETTINGS_MODULE=config.settings.production

WORKDIR /app/backend
# ライブラリだけ先に入れる（コードを変えても、ここはキャッシュが効く）
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY backend/ ./
COPY --from=frontend /app/frontend/dist /app/frontend/dist

# 管理画面の CSS などを集める。設定を読み込むためだけのダミーの値で動かす（本物の秘密は使わない）
RUN DJANGO_SECRET_KEY=build-only DATABASE_URL=postgres://build:build@localhost/build \
    AWS_STORAGE_BUCKET_NAME=build AWS_S3_ENDPOINT_URL=https://build.invalid \
    AWS_S3_REGION_NAME=build AWS_ACCESS_KEY_ID=build AWS_SECRET_ACCESS_KEY=build \
    APPS_SCRIPT_MAIL_URL=https://build.invalid APPS_SCRIPT_MAIL_SECRET=build \
    CONTACT_EMAIL=build@example.com \
    python manage.py collectstatic --noinput

# root で動かさない（アプリはファイルを書かないので、読めれば十分。図は B2 に保存する）
RUN useradd --create-home studia
USER studia

CMD ["sh", "start.sh"]
