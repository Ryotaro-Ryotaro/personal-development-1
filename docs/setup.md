# 開発環境の作り方

最終更新: 2026-12-17。手元の PC（Windows + WSL2 の Ubuntu を想定）で、Studia を動かすまでの手順。使うツールとバージョンの理由は `docs/designs.md` の 1 章を参照。

## 1. 入れておくもの

| ツール | 確かめ方 | 入れ方 |
| :---- | :---- | :---- |
| Git | `git --version` | Ubuntu に最初から入っている |
| Docker Desktop | `docker compose version` | Windows に Docker Desktop を入れ、Settings → Resources → WSL integration で Ubuntu をオンにする |
| uv | `uv --version` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Python 3.13 | `uv python list --only-installed` | `uv python install 3.13`（uv が管理する。PC 全体の Python は変えない） |
| Node.js 24 | `node --version` | nvm を入れて `nvm install 24`、`nvm alias default 24` |

## 2. 初めて動かすとき

```bash
# リポジトリを取ってくる
git clone https://github.com/Ryotaro-Ryotaro/personal-development-1.git
cd personal-development-1

# PostgreSQL と Mailpit を起動する（止めるときは docker compose down。データは残る）
docker compose up -d

# バックエンド
cd backend
cp .env.example .env          # DJANGO_SECRET_KEY は長いランダムな文字列に変える
uv sync                       # 依存ライブラリを入れる（.venv が作られる）
uv run python manage.py migrate
uv run python manage.py seed  # 開発用のダミーデータ
uv run python manage.py runserver   # http://localhost:8000

# フロントエンド（別のターミナルで）
cd frontend
npm install
npm run dev                   # http://localhost:5173
```

`seed` は開発用のダミーデータ（自作の文章）を入れる。何度実行しても同じ状態になり、本番（DEBUG=False）では動かない。入るアカウントは次のとおり（パスワードはどれも `studia-dev-pass`。seed を実行するたびにこのパスワードにそろう）。

| メールアドレス | 種類 |
| :---- | :---- |
| admin@example.com | 管理者（管理画面と編集画面を使える） |
| taro@example.com、hanako@example.com | 一般ユーザー |

`DJANGO_SECRET_KEY` は次のコマンドで作れる。

```bash
uv run python -c "import secrets; print(secrets.token_urlsafe(50))"
```

## 3. ふだん使う URL

| URL | 中身 |
| :---- | :---- |
| http://localhost:5173 | 画面（React）。`/api` へのリクエストは Django に転送される |
| http://localhost:8000/admin/ | Django 管理画面 |
| http://localhost:8000/api/v1/schema/ | API の OpenAPI のスキーマ（開発中だけ誰でも見られる） |
| http://localhost:8025 | Mailpit。Django が送ったメール（招待、パスワード再設定、コメントの知らせ）が届く |

## 4. テストと Lint（PR の前に通す。CI でも同じものが走る）

```bash
# バックエンド（backend/ で。テストには PostgreSQL が要る）
uv run ruff check .
uv run ruff format --check .      # 直すときは uv run ruff format .
uv run python manage.py makemigrations --check --dry-run
uv run pytest

# フロントエンド（frontend/ で）
npm run lint
npm run format:check              # 直すときは npm run format
npm run typecheck
npm test
npm run build
```

## 5. API の型を作り直す

バックエンドの API を変えたら、フロントの型（`frontend/src/api/schema.d.ts`）を作り直してコミットする。

```bash
cd frontend
npm run gen:api
```

## 6. 困ったとき

- **DB を最初から作り直したい**: `docker compose down -v` でデータごと消し、`docker compose up -d`、`uv run python manage.py migrate`、`uv run python manage.py seed`
- **runserver が「connection refused」で止まる**: PostgreSQL が動いていない。`docker compose ps` で `db` が動いているか確かめる
- **ポート 5432 が使われている**: PC に別の PostgreSQL が動いている。止めるか、compose.yaml のポートを変えて `.env` の `DATABASE_URL` も合わせる
