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

## 6. PWA（ホーム画面への追加）を確かめる

Service Worker は開発中のサーバー（`npm run dev`）では動かないので、本番と同じ形にまとめてから確かめる。Django（runserver）は動かしておく。

```bash
cd frontend
npm run build      # 本番と同じ形にまとめる（dist/ に manifest と Service Worker ができる）
npm run preview    # http://localhost:4173 で開く。/api は Django に転送される
```

- Chrome で http://localhost:4173 を開くと、アドレスバーの右にインストールのアイコンが出る
- F12 → Application → Manifest でアイコンと名前、Service Workers で動いているかを見られる
- スマホの「ホーム画面に追加」は https が要るので、本番を作ってから確かめる

アイコンを作り直すときは、リポジトリ直下で次を実行する（Pillow はバックエンドに入っている）。

```bash
uv run --project backend python frontend/scripts/make_icons.py
```

## 7. 本番（Render）

本番の置き場は docs/decisions/0012。Render の無料のサービス 1 つで、リポジトリ直下の `Dockerfile` からイメージを作る（Node で React をビルド → Python で Django を動かし、ビルドした画面も配る）。起動のたびに `migrate` を当ててから gunicorn を動かす（`backend/start.sh`）。

### 7-1. 手元で本番のイメージを試す

```bash
# リポジトリ直下で
docker build -t studia:local .
```

### 7-2. Render にサービスを作る（最初の 1 回）

1. Render の画面で「New」→「Blueprint」→ このリポジトリを選ぶ。GitHub に Render を入れるか聞かれたら、「Only select repositories」でこのリポジトリだけを選ぶ。リポジトリ直下の `render.yaml`（名前 studia、Docker、Free、Singapore、main）のとおりにサービスができる
2. 秘密の値を聞かれるので、控えておいた値を入れる（チャットや GitHub には貼らない）

| 環境変数 | 値 |
| :---- | :---- |
| `DATABASE_URL` | Neon の接続文字列のうち、接続のまとめ役を通さない直接のもの（`neon init` で作ったリポジトリ直下の `.env.local` の `DATABASE_URL_UNPOOLED`） |
| `AWS_STORAGE_BUCKET_NAME` | B2 のバケットの名前 |
| `AWS_S3_ENDPOINT_URL` | B2 の Endpoint に `https://` を付けたもの |
| `AWS_S3_REGION_NAME` | B2 の Endpoint の真ん中（例: `us-west-004`） |
| `AWS_ACCESS_KEY_ID` | B2 の keyID |
| `AWS_SECRET_ACCESS_KEY` | B2 の applicationKey |
| `APPS_SCRIPT_MAIL_URL` | メールの中継（Apps Script）のウェブアプリの URL（7-7） |
| `APPS_SCRIPT_MAIL_SECRET` | メールの中継の合言葉（7-7） |
| `CONTACT_EMAIL` | 管理者の Gmail のアドレス（利用規約の問い合わせ先と、メールの送り主の表示） |

`DJANGO_SECRET_KEY` は Render が作る。URL（`ALLOWED_HOSTS`、メールのリンクの先）は、Render が入れる `RENDER_EXTERNAL_HOSTNAME`・`RENDER_EXTERNAL_URL` から自動で決まる。

3. Blueprint の「Syncs」に緑のチェックが付いたら、左の「Resources」→ サービス `studia` を開く。状態が「Live」になり、「Logs」に `Listening at:` が出ていれば起動している
4. サービスの URL を開く。名前 `studia` がほかで使われていると、Render が後ろに文字を足す（例: `https://studia-xxxx.onrender.com`）。本番の URL は、リポジトリ（public）には書かない

### 7-3. 自分の管理者アカウントを作る（最初の 1 回）

無料の Render ではサーバーの中でコマンドを打てないので、手元から本番の DB に向けて実行する。

```bash
cd backend
# .env.local の DATABASE_URL_UNPOOLED（本番の DB）を、このコマンドの中だけで使う
( set -a; . ../.env.local; set +a; DATABASE_URL="$DATABASE_URL_UNPOOLED" uv run python manage.py createsuperuser )
```

全体を `( )` で囲むのは、本番の接続先をターミナルに残さないため。残っていると、そのあと同じターミナルで `runserver` などを動かしたときに、本番の DB につながってしまう。`.env.local` は `neon init` が作ったファイル（Git には入らない）。

`seed` は本番では動かない（DEBUG=False のときは止まる）。

### 7-4. 本番で確かめること

- ログイン（作った管理者で）
- 「パスワードを忘れた」で、自分の Gmail に【Studia】のメールが届く（7-7 のメールの中継を置いてから）
- 編集画面で図をアップロードし、プレビューに出る（B2 に保存できている）

ログインと図は 2026-12-21 に確認した。メールは、最初の Gmail の SMTP では送れていなかった（Render の無料プランは SMTP を通さない。decisions/0014）。

### 7-5. 更新

main にマージすると、Render が自動でビルドし直して入れ替える（数分）。

### 7-6. 書き起こしたテーマを本番に取り込む

`import_topics`（`docs/content-guide.md` の 5 章）を、PC から本番の DB と図の置き場（B2）に向けて動かす。そのための設定が `config/settings/remote.py` で、接続先と鍵をリポジトリ直下の `.env.local`（Git の対象外）から読む。

`.env.local` には、`neon init` が書いた `DATABASE_URL_UNPOOLED` のほかに、B2 の値を足しておく（最初の 1 回）。鍵は、Render が使うものとは別に、PC 用のもの（名前 `studia-pc`、Studia のバケットだけ、読み書き）を作る。PC の鍵だけを止められるようにするため。

```text
AWS_ACCESS_KEY_ID=（PC 用の鍵の keyID）
AWS_SECRET_ACCESS_KEY=（PC 用の鍵の applicationKey）
AWS_STORAGE_BUCKET_NAME=（Render と同じ）
AWS_S3_ENDPOINT_URL=（Render と同じ）
AWS_S3_REGION_NAME=（Render と同じ）
```

```bash
cd backend
DJANGO_SETTINGS_MODULE=config.settings.remote uv run python manage.py import_topics ~/studia-materials/線形代数学.txt --dry-run
DJANGO_SETTINGS_MODULE=config.settings.remote uv run python manage.py import_topics ~/studia-materials/線形代数学.txt
```

`DJANGO_SETTINGS_MODULE` を付けないと、手元の DB（Docker）に取り込む（図は `backend/media/` に入る）。試すときはこちらを使う。

ふだんは、Claude Code で `/import-topics ~/studia-materials/線形代数学.txt` と打つ。形と数式の確かめ、`--dry-run`、書き込む前の確認を順に行う（`docs/content-guide.md` の 5-5）。

### 7-7. メールの中継（Google Apps Script）を置く（最初の 1 回）

Render の無料プランは、メールの通信（SMTP）を外に通さない。そこで、管理者の Google アカウントに小さなスクリプト（`docs/apps-script/mail.gs`）をウェブアプリとして置き、Django から HTTPS で頼んで Gmail から送る（decisions/0014）。送れるのは 1 日 100 件ほどまで。

1. 合言葉を作る。ターミナルで次を実行し、出た文字列を控える（チャットや GitHub には貼らない）
   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(32))"
   ```
2. 管理者の Google アカウントで https://script.google.com を開き、「新しいプロジェクト」を作る。名前は「Studia メール」。`コード.gs` の中身をすべて消し、`docs/apps-script/mail.gs` の中身を貼って保存する
3. 左の歯車（プロジェクトの設定）→ いちばん下の「スクリプト プロパティを追加」で、プロパティ `STUDIA_MAIL_SECRET`、値に 1 の合言葉を入れて保存する
4. エディタに戻り、上の関数の選び方で `sendTestMail` を選んで「実行」する。権限を求められるので、自分のアカウントを選ぶ。「Google はこのアプリを検証していません」と出たら「詳細」→「Studia メール（安全ではないページ）に移動」→「許可」。自分の Gmail に「【Studia】メールの中継の試し」が届けばよい（自分で書いたスクリプトなので、検証されていなくて問題ない）
5. 右上の「デプロイ」→「新しいデプロイ」→ 種類の歯車で「ウェブアプリ」を選ぶ。「次のユーザーとして実行」は「自分」、「アクセスできるユーザー」は「全員」にしてデプロイする。出てきたウェブアプリの URL（`/exec` で終わる）を控える。「全員」にしないと Render から呼べない。合言葉が合わない頼みは送らないので、URL を知られても送られない
6. Render のサービス `studia` →「Environment」で、`APPS_SCRIPT_MAIL_URL`（5 の URL）、`APPS_SCRIPT_MAIL_SECRET`（1 の合言葉）、`CONTACT_EMAIL`（管理者の Gmail のアドレス）を足し、古い `EMAIL_HOST_USER`・`EMAIL_HOST_PASSWORD` を消して保存する。保存すると、Render が入れ直す
7. Gmail のアプリ パスワードは要らなくなったので、Google アカウントの「アプリ パスワード」から消す
8. 本番の「パスワードを忘れた」で、自分の Gmail にメールが届くことを確かめる

スクリプトを直したときは、「デプロイ」→「デプロイを管理」→ 鉛筆 →「バージョン」を「新バージョン」にしてデプロイし直す（URL は変わらない）。

うまく送れないときは、Render の「Logs」に `AppsScriptMailError` が出る。`forbidden` は合言葉の違い、「返事を読めません」はウェブアプリの「アクセスできるユーザー」が「全員」になっていない、`daily_quota_exceeded` は 1 日の上限。

## 8. 困ったとき

- **DB を最初から作り直したい**: `docker compose down -v` でデータごと消し、`docker compose up -d`、`uv run python manage.py migrate`、`uv run python manage.py seed`
- **runserver が「connection refused」で止まる**: PostgreSQL が動いていない。`docker compose ps` で `db` が動いているか確かめる
- **ポート 5432 が使われている**: PC に別の PostgreSQL が動いている。止めるか、compose.yaml のポートを変えて `.env` の `DATABASE_URL` も合わせる
