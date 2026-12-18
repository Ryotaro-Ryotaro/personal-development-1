#!/bin/sh
# 本番のサーバーを起動する（Dockerfile の CMD）。
# Render の無料のサービスでは「デプロイの前のコマンド」が使えないので、起動のたびにマイグレーションを当てる
# （当てるものがなければすぐ終わる）
set -e
python manage.py migrate --noinput
# 無料のサービスは 512MB なので、2 プロセス × 4 スレッドにする。PORT は Render が決める
exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers 2 --threads 4 --timeout 60 \
    --access-logfile -
