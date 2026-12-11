# 電電ポータル 詳細設計（開発環境と構成）

2026-12-11 時点。設計草案（大学生の勉強ハブ 設計草案）を、開発を始められる粒度まで具体化したもの。バージョンは 2026 年 12 月時点の公式情報で確認した。

## 結論

- Docker は PostgreSQL と Mailpit だけに使い、Django と React は PC 上で直接動かす。
- Python 3.13 + Django 5.2 LTS、Node.js 24 LTS、PostgreSQL 17 で固定する。Python のパッケージ管理は uv、フロントは npm。
- フォルダは「バックは Django アプリ単位、フロントは機能（feature）単位」で分ける。
- 開発前に決めておくべき項目は 16 個。そのうち、あとから変えにくい 6 個（ログイン方式、時刻の扱い、API の命名など）は週 1 の前に確定させる。

## 1. 使うツール

### 1-1. PC に入れるもの

| ツール         | バージョン   | 用途                                                                                                                               |
| :------------- | :----------- | :--------------------------------------------------------------------------------------------------------------------------------- |
| Git            | 最新         | バージョン管理                                                                                                                     |
| Docker Desktop | 最新         | PostgreSQL と Mailpit を動かす。Windows は WSL2 が必要                                                                             |
| Python         | 3.13         | バックエンド。Django 5.2 が対応している範囲で新しいもの                                                                            |
| uv             | 最新         | Python のバージョン管理・仮想環境・パッケージ管理をまとめて行う。pip より速く、ロックファイル（uv.lock）で全員同じ環境を再現できる |
| Node.js        | 24 LTS       | フロントエンド。長期サポート版で、ツール側の対応も十分に進んでいる                                                                 |
| npm            | Node.js 付属 | フロントのパッケージ管理                                                                                                           |
| VS Code        | 最新         | エディタ。拡張機能は下の表                                                                                                         |
| Claude Code    | 最新         | 開発の相棒。リポジトリ直下の CLAUDE.md を作成して読んで動く                                                                        |

VS Code の拡張機能: Python、Pylance、Ruff、ESLint、Prettier、Docker、GitLens（任意）、EditorConfig。

### 1-2. Docker の使い方

Docker で動かすのは「自分で書かないサーバー」だけにする。自分で書く Django と React は PC 上で直接動かす。

| サービス      | 動かし方                                   | 理由                                                                                             |
| :------------ | :----------------------------------------- | :----------------------------------------------------------------------------------------------- |
| PostgreSQL 17 | Docker                                     | インストール不要で、本番と同じ DB で開発できる。消して作り直すのもコマンド 1 つ                  |
| Mailpit       | Docker                                     | Django が送ったメールを、ブラウザ（http://localhost:8025）で確認できる。本物のメールは送られない |
| Django        | PC 上（uv run python manage.py runserver） | エラーの原因が Docker の設定かコードかで迷わない。デバッグや補完がそのまま効く                   |
| React（Vite） | PC 上（npm run dev）                       | 同上。ファイル保存時の自動更新も速い                                                             |

compose.yaml（リポジトリ直下）の中身は次の 2 サービスだけになる。DB のデータは名前付きボリュームに保存するので、コンテナを止めても消えない。

```yaml
services:
  db:
    image: postgres:17
    environment:
      POSTGRES_DB: denden
      POSTGRES_USER: denden
      POSTGRES_PASSWORD: denden
    ports: ["5432:5432"]
    volumes: [pgdata:/var/lib/postgresql/data]
  mailpit:
    image: axllent/mailpit
    ports: ["1025:1025", "8025:8025"]
volumes:
  pgdata:
```

開発中、フロント（localhost:5173）からの /api へのリクエストは Vite のプロキシで Django（localhost:8000）に転送する。こうするとブラウザから見て同じ場所への通信になり、Cookie や CORS で悩まずに済む。

### 1-3. バックエンドのライブラリ

| ライブラリ                         | 用途                                                             | 入れる時期 |
| :--------------------------------- | :--------------------------------------------------------------- | :--------- |
| Django 5.2（LTS）                  | 本体。2028 年 4 月までセキュリティ修正が出る                     | 週 1       |
| djangorestframework                | REST API                                                         | 週 1       |
| django-environ                     | .env から設定を読む（SECRET_KEY や DB の接続先）                 | 週 1       |
| psycopg（binary）                  | PostgreSQL への接続                                              | 週 1       |
| django-cors-headers                | 本番でフロントとドメインが分かれたときの CORS 設定               | 週 1       |
| drf-spectacular                    | API ドキュメント（OpenAPI）の自動生成                            | 週 1       |
| djangorestframework-simplejwt      | JWT 認証                                                         | 週 2       |
| django-filter                      | 一覧 API の絞り込み                                              | 週 4       |
| django-storages（S3）              | 本番の PDF 保存先（Cloudflare R2）。開発中は PC のフォルダに保存 | 週 7       |
| django-anymail                     | 本番のメール送信を Resend などの HTTP API で行う                 | 週 9       |
| pytest、pytest-django、factory-boy | テストとテストデータ作成                                         | 週 1       |
| Ruff                               | Lint と整形                                                      | 週 1       |

### 1-4. フロントエンドのライブラリ

| ライブラリ                                | 用途                                                                               | 入れる時期 |
| :---------------------------------------- | :--------------------------------------------------------------------------------- | :--------- |
| React、React DOM、TypeScript、Vite        | 本体                                                                               | 週 1       |
| React Router                              | 画面の切り替え（URL と画面の対応）                                                 | 週 1       |
| TanStack Query                            | API データの取得・キャッシュ・再取得                                               | 週 2       |
| React Hook Form、Zod、@hookform/resolvers | フォームと入力チェック                                                             | 週 2       |
| openapi-typescript                        | Django の OpenAPI から TypeScript の型を自動生成する。API とフロントの型ずれを防ぐ | 週 2       |
| react-markdown、rehype-sanitize           | ノートの Markdown 表示。sanitize で危険な HTML を除去する                          | 週 7       |
| Vitest、Testing Library                   | テスト                                                                             | 週 1       |
| ESLint、Prettier                          | Lint と整形                                                                        | 週 1       |

API の通信は axios を使わず、ブラウザ標準の fetch に薄いラッパー（api/client.ts）をかぶせる。トークンの付与と 401 時の再取得をここ 1 か所にまとめる。

## 2. フォルダ構成

バックエンドは Django の「アプリ」単位、フロントエンドは「機能（feature）」単位で分ける。どちらも「授業・課題・ノート」の同じ区切りになるので、どこに何があるか迷わない。

### 2-1. 全体

```
personal-development-1/
├── backend/                 Django（API サーバー）
├── frontend/                React（画面）
├── docs/
│   ├── designs.md           開発環境と構成（このファイル）
│   ├── requirements.md      要件・機能設計（機能、画面、データ、API）
│   ├── setup.md             開発環境の作り方
│   └── decisions/           設計で迷って決めたことの記録（1 件 1 ファイル）
├── .github/
│   ├── workflows/
│   │   ├── ci.yml           PR ごとにテストと Lint
│   │   └── reminders.yml    締切通知の定期実行
│   ├── ISSUE_TEMPLATE/
│   └── pull_request_template.md
├── compose.yaml             PostgreSQL と Mailpit
├── .editorconfig            改行や文字コードをエディタ間でそろえる
├── .gitignore
├── CLAUDE.md                Claude Code への説明
└── README.md
```

### 2-2. バックエンド

```
backend/
├── config/                  プロジェクト全体の設定
│   ├── settings/
│   │   ├── base.py          共通設定
│   │   ├── local.py         開発用（DEBUG=True、Mailpit、ファイルは PC に保存）
│   │   └── production.py    本番用（DEBUG=False、R2、Resend）
│   ├── urls.py              /api/v1/ 以下を各アプリに振り分け
│   ├── asgi.py
│   └── wsgi.py
├── core/                    複数アプリで使う共通部品
│   ├── pagination.py
│   ├── permissions.py       IsOwner、IsCourseMember
│   └── emails.py            メール送信の共通処理
├── accounts/                ユーザー・認証
│   ├── models.py            User
│   ├── serializers.py
│   ├── views.py             登録、ログイン、メール認証、パスワード再設定、me
│   ├── urls.py
│   ├── admin.py
│   ├── tests/
│   └── migrations/
├── courses/                 授業・参加（構成は accounts と同じ）
├── assignments/             課題
│   ├── ...                  models.py など
│   └── management/commands/
│       └── send_due_reminders.py   締切通知メールを送るコマンド
├── notes/                   ノート・コメント・PDF 添付
├── templates/emails/        メール本文のテンプレート
├── conftest.py              pytest の共通設定
├── manage.py
├── pyproject.toml           依存ライブラリと Ruff・pytest の設定
├── uv.lock
└── .env.example
```

### 2-3. フロントエンド

```
frontend/
├── public/
├── src/
│   ├── main.tsx             入口
│   ├── app/
│   │   ├── App.tsx
│   │   ├── router.tsx       URL と画面の対応表
│   │   └── providers.tsx    TanStack Query など全体の設定
│   ├── api/
│   │   ├── client.ts        fetch のラッパー（トークン付与、401 の処理）
│   │   └── schema.d.ts      OpenAPI から自動生成した型（手で編集しない）
│   ├── features/
│   │   ├── auth/
│   │   │   ├── api.ts       この機能の API 呼び出し
│   │   │   ├── hooks.ts     useLogin など
│   │   │   ├── components/  この機能だけで使う部品
│   │   │   └── pages/       LoginPage.tsx、SignupPage.tsx など
│   │   ├── dashboard/
│   │   ├── courses/
│   │   ├── assignments/
│   │   └── notes/
│   ├── components/          全体で使う部品
│   │   ├── Button/
│   │   │   ├── Button.tsx
│   │   │   └── Button.module.css
│   │   └── Header/
│   ├── styles/
│   │   ├── reset.css
│   │   ├── variables.css    色・余白・文字サイズの CSS 変数
│   │   └── global.css
│   ├── lib/                 日付の整形などの小さな関数
│   └── test/setup.ts
├── index.html
├── vite.config.ts           /api を Django に転送するプロキシ設定
├── tsconfig.json
├── eslint.config.js
├── .prettierrc
├── package.json
└── .env.example
```

### 2-4. 命名規則

| 対象 | ルール | 例 |
| :---- | :---- | :---- |
| Django アプリ名 | 英小文字の複数形 | courses、assignments |
| モデル名 | 単数形の PascalCase | Course、NoteComment |
| Python の変数・関数・フィールド | snake_case | due_at、send_due_reminders |
| API の URL | 英小文字の複数形、単語はハイフン | /api/v1/assignments/、/api/v1/auth/password-reset/ |
| API の JSON のキー | snake_case のまま（フロントでも変換しない） | {"due_at": "..."} |
| React コンポーネント | PascalCase。ファイル名も同じ | AssignmentList.tsx |
| ページ | 末尾に Page | DashboardPage.tsx |
| フック | use から始める camelCase | useAssignments |
| CSS Modules | コンポーネント名.module.css、クラス名は camelCase | Button.module.css の .primaryButton |
| ブランチ | 種類/内容 | feature/assignment-list、fix/login-error |
| コミット | Conventional Commits、本文は日本語でよい | feat: 課題一覧画面を追加 |

## 3. 開発前に決めておくこと

「週 1 の前」の項目は、あとから変えるとデータベースや大量のコードを作り直すことになるもの。残りは該当する週までに決めればよい。おすすめで問題なければ、そのまま確定にする。

| # | 項目 | 決定事項 | 理由 | 期限 |
| :---- | :---- | :---- | :---- | :---- |
| 1 | Docker の範囲 | PostgreSQL と Mailpit だけ | 1-2 の通り | 週 1 の前 |
| 2 | ログイン ID | メールアドレスでログイン。username は持たず、表示名（display_name）を持つ | Django は最初のマイグレーションの後にユーザーモデルを変えるのが非常に難しい | 週 1 の前 |
| 3 | 時刻の扱い | DB には UTC で保存（USE_TZ=True）、画面は日本時間で表示。締切は日付と時刻の両方を持つ | 締切通知の「24 時間前」を正しく計算するため | 週 1 の前 |
| 4 | 言語 | 画面もエラーメッセージも日本語のみ（LANGUAGE_CODE=ja） | 利用者が日本の学生だけのため | 週 1 の前 |
| 5 | API の形 | /api/v1/、JSON は snake_case、エラーは DRF 標準の形、一覧は 20 件ずつのページ分け | フロントとバックで約束を先にそろえておく | 週 1 の前 |
| 6 | 学期の持ち方 | 「2027前期」のような文字ではなく、年（2027）と学期（前期・後期・通年・集中）に分ける。曜日と時限は空欄も可 | 並べ替えや検索がしやすく、集中講義にも対応できる | 週 1 の前 |
| 7 | 本番でのログインの保ち方 | フロントと API を同じドメインの下に置く（例: denden.example と api.denden.example） | ドメインが別だと、Safari などがリフレッシュ用の Cookie を送らず、ログインがすぐ切れる。独自ドメインを取る理由がもう 1 つ増える | 週 2 |
| 8 | 独自ドメイン | GitHub Student Developer Pack の無料ドメイン（Name.com、Namecheap の .me 1 年分、.TECH 1 年分など）を使う | メール送信と #7 の両方で必要。学生なら初年度は無料にできる | 週 9（申請は今のうちに） |
| 9 | GitHub の設定 | GitHub Student Developer Pack で GitHub Pro を有効にし、main にブランチ保護（PR 経由でのみマージ、CI の成功を必須）をかける | private リポジトリのブランチ保護は無料プランでは使えないが、Student Pack の GitHub Pro なら使える | 週 1 |
| 10 | Issue とマイルストーン | ロードマップの段階ごとにマイルストーンを作り、作業を Issue に分ける。ラベルは feature、bug、docs、chore | 進み具合と遅れが一目で分かる | 週 1 |
| 11 | テストの方針 | バックエンドの権限（他人の課題やノートが見えないこと）は必ずテストを書く。フロントは重要なフォームだけ | 個人開発で全部書くと続かない。漏れると困る所に集中する | 週 1 |
| 12 | 画面の見た目 | コードの前に主要 4 画面（ダッシュボード、課題一覧、ノート詳細、ログイン）の簡単なワイヤーフレームを作り、色と文字サイズを variables.css に決める | CSS Modules は自由度が高い分、最初に基準がないと画面ごとに見た目がばらつく | 週 2 |
| 13 | 開発用のサンプルデータ | コマンド 1 つ（python manage.py seed）で授業・課題・ノートが入るようにする | 画面を作るたびに手で入力しなくて済む | 週 4 |
| 14 | PDF の安全対策 | 拡張子だけでなくファイルの中身でも PDF か確認する。ダウンロードは権限チェック付きの API 経由のみ | 他人のノートの PDF を URL だけで見られないようにする | 週 7 |
| 15 | アカウント削除と利用規約 | MVP にアカウント削除を入れ、公開前に簡単な利用規約とプライバシーポリシーのページを作る | 友人とはいえ他人のメールアドレスを預かるため | 週 11 |
| 16 | ライセンス | private の間は不要。public にするときに MIT ライセンスを付ける | ポートフォリオとして見せる際の一般的な選択 | public 化のとき |

## 4. 次にやること

- このドキュメントを読んで、3 の表で変えたい項目があればコメントか本文で書き換える。
- 確定したら、このドキュメント（designs.md）と CLAUDE.md に反映し、週 1 の環境構築に入る。
- GitHub Student Developer Pack に申請しておく（審査に数日かかることがある）。

## 参考

- [Django のダウンロードとサポート期間](https://www.djangoproject.com/download/)
- [Django REST framework（PyPI）](https://pypi.org/project/djangorestframework/)
- [Node.js のリリース一覧](https://nodejs.org/en/about/releases/)
- [GitHub Student Developer Pack](https://education.github.com/pack)
