# レジュモン 詳細設計（開発環境と構成）

最終更新: 2026-12-13。アプリを「どう作るか」（ツールとバージョン、Docker、ライブラリ、フォルダ構成、命名規則、開発前に決めること）をまとめる。何を作るかは `CLAUDE.md` と `docs/requirements.md`、Claude API まわりは `docs/ai.md` を参照。バージョンは 2026 年 12 月時点の公式情報で確認した。

2026-12-11 にテーマを「課題管理とノート共有（電電ポータル）」から「問題データベース（レジュモン）」に変えた。開発環境（言語、バージョン、Docker、命名規則、フォルダの分け方の考え方）は変えず、ライブラリ、フォルダの中身、決めておくことをテーマに合わせて直した。

## 結論

- Docker は PostgreSQL と Mailpit だけに使い、Django と React は PC 上で直接動かす。
- Python 3.13 + Django 5.2 LTS、Node.js 24 LTS、PostgreSQL 17 で固定する。Python のパッケージ管理は uv、フロントは npm。
- 新しく Claude API（公式 Python SDK `anthropic`）、数式の KaTeX、PWA を使う。どれも入れる前に開発者の了承を取る（CLAUDE.md の方針）。
- フォルダは「バックは Django アプリ単位、フロントは機能（feature）単位」で分ける。
- 開発前に決めておくべき項目は 21 個。そのうち、あとから変えにくい 6 個（ログイン方式、時刻の扱い、API の形など）は週 1 の前に確定させる。

## 1. 使うツール

### 1-1. PC に入れるもの

| ツール         | バージョン   | 用途                                                                                                                               |
| :------------- | :----------- | :--------------------------------------------------------------------------------------------------------------------------------- |
| Git            | 最新         | バージョン管理                                                                                                                     |
| Docker Desktop | 最新         | PostgreSQL と Mailpit を動かす。Windows は WSL2 が必要                                                                             |
| Python         | 3.13         | バックエンド。Django 5.2 が対応している範囲で新しいもの                                                                            |
| uv             | 最新         | Python のバージョン管理・仮想環境・パッケージ管理をまとめて行う。pip より速く、ロックファイル（uv.lock）で全員同じ環境を再現できる |
| Node.js        | 24 LTS       | フロントエンド。長期サポート版（2028 年 4 月までセキュリティ修正）                                                                 |
| npm            | Node.js 付属 | フロントのパッケージ管理                                                                                                           |
| VS Code        | 最新         | エディタ。拡張機能は下に記載                                                                                                       |
| Claude Code    | 最新         | 開発の相棒。リポジトリ直下の CLAUDE.md を読んで動く                                                                                |

VS Code の拡張機能: Python、Pylance、Ruff、ESLint、Prettier、Docker、GitLens（任意）、EditorConfig。

**アカウント:** Claude API を使うために、Anthropic Console（platform.claude.com）のアカウントと API キーが必要（週 5 まで）。キーは `backend/.env` の `ANTHROPIC_API_KEY` に入れ、コミットしない。Console で月の利用上限も設定する（#18）。

### 1-2. Docker の使い方

Docker で動かすのは「自分で書かないサーバー」だけにする。自分で書く Django と React は PC 上で直接動かす。

| サービス      | 動かし方                                   | 理由                                                                                             |
| :------------ | :----------------------------------------- | :----------------------------------------------------------------------------------------------- |
| PostgreSQL 17 | Docker                                     | インストール不要で、本番と同じ DB で開発できる。消して作り直すのもコマンド 1 つ                  |
| Mailpit       | Docker                                     | Django が送ったメールを、ブラウザ（http://localhost:8025）で確認できる。本物のメールは送られない |
| Django        | PC 上（uv run python manage.py runserver） | エラーの原因が Docker の設定かコードかで迷わない。デバッグや補完がそのまま効く                   |
| React（Vite） | PC 上（npm run dev）                       | 同上。ファイル保存時の自動更新も速い                                                             |

compose.yaml（リポジトリ直下）の中身は次の 2 サービスだけになる。DB のデータは名前付きボリュームに保存するので、コンテナを止めても消えない。検索に使う pg_trgm は公式の postgres イメージに最初から入っていて、マイグレーションで有効にするだけでよい。

```yaml
services:
  db:
    image: postgres:17
    environment:
      POSTGRES_DB: rejumon
      POSTGRES_USER: rejumon
      POSTGRES_PASSWORD: rejumon
    ports: ["5432:5432"]
    volumes: [pgdata:/var/lib/postgresql/data]
  mailpit:
    image: axllent/mailpit
    ports: ["1025:1025", "8025:8025"]
volumes:
  pgdata:
```

開発中、フロント（localhost:5173）からの /api へのリクエストは Vite のプロキシで Django（localhost:8000）に転送する。こうするとブラウザから見て同じ場所への通信になり、Cookie や CORS で悩まずに済む。

開発中の PDF は `backend/media/` に保存する（.gitignore 済み）。本番は Cloudflare R2 などに保存する（#21）。

### 1-3. バックエンドのライブラリ

「了承」は、CLAUDE.md の方針により、入れる前に理由を説明して開発者の了承を取るもの。

| ライブラリ                         | 用途                                                                       | 入れる時期 | 了承 |
| :--------------------------------- | :------------------------------------------------------------------------- | :--------- | :--- |
| Django 5.2（LTS）                  | 本体。2028 年 4 月までセキュリティ修正が出る                               | 週 1       |      |
| djangorestframework                | REST API                                                                   | 週 1       |      |
| django-environ                     | .env から設定を読む（SECRET_KEY、DB の接続先、API キー、予算など）         | 週 1       |      |
| psycopg（binary）                  | PostgreSQL への接続                                                        | 週 1       |      |
| django-cors-headers                | 本番でフロントとドメインが分かれたときの CORS 設定                         | 週 1       |      |
| drf-spectacular                    | API ドキュメント（OpenAPI）の自動生成                                      | 週 1       |      |
| pytest、pytest-django、factory-boy | テストとテストデータ作成                                                   | 週 1       |      |
| Ruff                               | Lint と整形                                                                | 週 1       |      |
| djangorestframework-simplejwt      | JWT 認証                                                                   | 週 2       |      |
| pypdf                              | アップロードされた PDF のページ数の確認と、壊れた・暗号化された PDF の検出 | 週 4       | 要   |
| anthropic                          | Claude API の公式 SDK（Batch、構造化出力）。Pydantic も一緒に入る          | 週 5       | 要   |
| django-filter                      | 検索 API の絞り込み                                                        | 週 8       |      |
| django.contrib.postgres（標準）    | pg_trgm による日本語の部分一致検索（追加のインストールは不要）             | 週 8       |      |
| django-storages（S3）              | 本番の PDF 保存先（Cloudflare R2）。開発中は PC のフォルダに保存           | 週 12      |      |
| django-anymail                     | 本番のメール送信を Resend などの HTTP API で行う                           | 週 12      |      |

定期ジョブ（問題の作成）は Celery などの仕組みを入れず、management コマンドを GitHub Actions から 4 時間おきに動かす（`docs/ai.md` の 8 章）。開発中は本物の Claude API を呼ばず、偽物のクライアントで動かす（`docs/ai.md` の 9 章）。

### 1-4. フロントエンドのライブラリ

| ライブラリ                                | 用途                                                                               | 入れる時期 | 了承 |
| :---------------------------------------- | :--------------------------------------------------------------------------------- | :--------- | :--- |
| React、React DOM、TypeScript、Vite        | 本体                                                                               | 週 1       |      |
| React Router                              | 画面の切り替え（URL と画面の対応）                                                 | 週 1       |      |
| Vitest、Testing Library                   | テスト                                                                             | 週 1       |      |
| ESLint、Prettier                          | Lint と整形                                                                        | 週 1       |      |
| TanStack Query                            | API データの取得・キャッシュ・再取得                                               | 週 2       |      |
| React Hook Form、Zod、@hookform/resolvers | フォームと入力チェック                                                             | 週 2       |      |
| openapi-typescript                        | Django の OpenAPI から TypeScript の型を自動生成する。API とフロントの型ずれを防ぐ | 週 2       |      |
| react-markdown、rehype-sanitize           | 問題文・解答・解説の Markdown 表示。sanitize で危険な HTML を除去する              | 週 8       |      |
| katex、remark-math、rehype-katex          | 数式（LaTeX）の表示                                                                | 週 8       | 要   |
| vite-plugin-pwa                           | PWA（ホーム画面への追加、マニフェスト、Service Worker）                            | 週 11      | 要   |

API の通信は axios を使わず、ブラウザ標準の fetch に薄いラッパー（api/client.ts）をかぶせる。トークンの付与と 401 時の再取得をここ 1 か所にまとめる。

Markdown と数式の表示は `components/Markdown/` の 1 か所にまとめる。AI が作った文章を表示するので、HTML は必ず sanitize する。rehype-sanitize と rehype-katex を並べる順番と、許可するクラス名の設定で数式が消えることがあるので、実装するときに公式の説明で確かめ、危険な HTML（`<script>` や `onerror`）が消えることをテストで確認する。

## 2. フォルダ構成

バックエンドは Django の「アプリ」単位、フロントエンドは「機能（feature）」単位で分ける。どちらも「授業・資料・問題・小テスト」の同じ区切りになるので、どこに何があるか迷わない。

### 2-1. 全体

```
personal-development-1/
├── backend/                 Django（API サーバー）
├── frontend/                React（画面）
├── docs/
│   ├── designs.md           開発環境と構成（このファイル）
│   ├── requirements.md      要件・機能設計（機能、画面、データ、API、権限、ロードマップ）
│   ├── ai.md                Claude API 連携（作成の流れ、プロンプト、使用量と予算）
│   ├── setup.md             開発環境の作り方（週 1 で作成）
│   └── decisions/           設計で迷って決めたことの記録（1 件 1 ファイル）
├── .github/
│   ├── workflows/
│   │   ├── ci.yml           PR ごとにテストと Lint
│   │   └── generation.yml   問題作成の定期ジョブ（4 時間おき）
│   ├── ISSUE_TEMPLATE/
│   └── pull_request_template.md
├── compose.yaml             PostgreSQL と Mailpit
├── .editorconfig            改行や文字コードをエディタ間でそろえる
├── .gitignore
├── CLAUDE.md                Claude Code への説明（何を作るか、決定事項）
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
│   ├── permissions.py       IsAdmin、IsOwner、IsCreatorOrAdmin
│   ├── text.py              表記ゆれの正規化（全角英数→半角など）
│   └── emails.py            メール送信の共通処理
├── accounts/                ユーザー・招待制の登録・認証
│   ├── models.py            User、AllowedEmail
│   ├── serializers.py
│   ├── views.py             登録、ログイン、パスワード再設定、me
│   ├── services.py          アカウントの削除（資料の削除と依頼の取り消しを含む）
│   ├── urls.py
│   ├── admin.py             管理画面からの削除も services.py を通す
│   ├── tests/
│   └── migrations/
├── courses/                 授業・単元（構成は accounts と同じ）。admin.py に単元の承認・統合
├── materials/               資料 PDF（アップロード、検査、配信、削除）
│   ├── validators.py        中身が PDF か、サイズとページ数の上限、同じファイルがないか
│   └── services.py          資料の削除（依頼の取り消し → 行とファイルの削除）
├── problems/                問題・キーワード・誤り報告・検索・類題
├── generation/              Claude API による作成と、使用量・予算
│   ├── models.py            GenerationRequest、ApiUsage、MonthlyUsage
│   ├── ai/
│   │   ├── client.py        Anthropic クライアントを作る唯一の場所（AI_BACKEND で本物と偽物を切り替える）
│   │   ├── fake.py          開発中とテストで使う偽物のクライアント（ai.md の 9 章）
│   │   ├── prompts.py       指示文
│   │   ├── schemas.py       出力の JSON スキーマと Pydantic のモデル
│   │   ├── pricing.py       トークン数から概算金額を計算
│   │   └── budget.py        予算のチェック
│   ├── services.py          依頼の作成、Batch の送信、結果の取り込み
│   └── management/commands/
│       └── run_generation.py   定期ジョブ（取り込み → 送信 → 通知）
├── quizzes/                 小テストの出題、解答記録（Attempt）、復習リスト
├── notifications/           通知（アプリ内 + メール）
├── plans/                   勉強計画エージェント（第 2 段階）
├── templates/emails/        メール本文のテンプレート
├── scripts/                 プロンプトを試す使い捨てのスクリプト（本番では使わない）
├── media/                   開発中の PDF の保存先（コミットしない）
├── conftest.py              pytest の共通設定（Claude API のモックもここ）
├── manage.py
├── pyproject.toml           依存ライブラリと Ruff・pytest の設定
├── uv.lock
└── .env.example
```

### 2-3. フロントエンド

```
frontend/
├── public/                  PWA のアイコンなど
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
│   │   ├── home/
│   │   ├── courses/
│   │   ├── materials/       アップロード、PDF 表示、作成状況
│   │   ├── problems/        検索、詳細、編集、類題、誤り報告
│   │   ├── quizzes/         小テスト、復習リスト
│   │   ├── notifications/
│   │   ├── account/         マイページ、使用量
│   │   └── print/           印刷用の画面
│   ├── components/          全体で使う部品
│   │   ├── Button/
│   │   │   ├── Button.tsx
│   │   │   └── Button.module.css
│   │   ├── Header/
│   │   ├── Markdown/        Markdown + KaTeX の表示（sanitize もここ）
│   │   └── PdfViewer/       Blob の URL で PDF を表示
│   ├── styles/
│   │   ├── reset.css
│   │   ├── variables.css    色・余白・文字サイズの CSS 変数
│   │   ├── global.css
│   │   └── print.css        印刷用（@media print）
│   ├── lib/                 日付の整形などの小さな関数
│   └── test/setup.ts
├── index.html
├── vite.config.ts           /api を Django に転送するプロキシ、PWA の設定
├── tsconfig.json
├── eslint.config.js
├── .prettierrc
├── package.json
└── .env.example
```

### 2-4. 命名規則

| 対象 | ルール | 例 |
| :---- | :---- | :---- |
| Django アプリ名 | 英小文字。原則は複数形（generation のように複数形が不自然なものはそのまま） | courses、problems、generation |
| モデル名 | 単数形の PascalCase | Course、GenerationRequest |
| Python の変数・関数・フィールド | snake_case | review_on、run_generation |
| 選択肢の値（choices） | 英小文字の snake_case。画面の表示名は日本語 | basic（基礎）、from_material |
| API の URL | 英小文字の複数形、単語はハイフン | /api/v1/problems/、/api/v1/generation-requests/ |
| API の JSON のキー | snake_case のまま（フロントでも変換しない） | {"source_pages": [3, 4]} |
| React コンポーネント | PascalCase。ファイル名も同じ | ProblemCard.tsx |
| ページ | 末尾に Page | ProblemDetailPage.tsx |
| フック | use から始める camelCase | useProblems |
| CSS Modules | コンポーネント名.module.css、クラス名は camelCase | Button.module.css の .primaryButton |
| 環境変数 | 英大文字の snake_case。Claude 関係は CLAUDE_ か AI_ で始める | AI_MONTHLY_BUDGET_JPY |
| ブランチ | 種類/内容 | feature/problem-search、fix/login-error |
| コミット | Conventional Commits、本文は日本語でよい | feat: 問題の検索画面を追加 |

## 3. 開発前に決めておくこと

「週 1 の前」の項目は、あとから変えるとデータベースや大量のコードを作り直すことになるもの。残りは該当する週までに決めればよい。おすすめで問題なければ、そのまま確定にする。週の番号は requirements.md の 9 章のロードマップ。

| # | 項目 | 決定事項 | 理由 | 期限 |
| :---- | :---- | :---- | :---- | :---- |
| 1 | Docker の範囲 | PostgreSQL と Mailpit だけ | 1-2 の通り | 週 1 の前 |
| 2 | ログイン ID | メールアドレスでログイン。username は持たず、表示名（display_name）を持つ。登録できるのは許可メール（AllowedEmail）にあるアドレスだけ | Django は最初のマイグレーションの後にユーザーモデルを変えるのが非常に難しい | 週 1 の前 |
| 3 | 時刻の扱い | DB には UTC で保存（USE_TZ=True）、画面は日本時間で表示。復習日と月の区切り（使用量）は日本時間で決める | 「2 週間後」や「今月」が日本の日付とずれないようにするため | 週 1 の前 |
| 4 | 言語 | 画面もエラーメッセージも日本語のみ（LANGUAGE_CODE=ja）。AI の出力も日本語 | 利用者が日本の学生だけのため | 週 1 の前 |
| 5 | API の形 | /api/v1/、JSON は snake_case、エラーは DRF 標準の形、一覧は 20 件ずつのページ分け | フロントとバックで約束を先にそろえておく | 週 1 の前 |
| 6 | 学期の持ち方 | 授業は「2027前期」のような文字ではなく、年（2027）と学期（前期・後期・通年・集中）に分ける | 並べ替えや絞り込みがしやすく、集中講義にも対応できる | 週 1 の前 |
| 7 | 本番でのログインの保ち方 | フロントと API を同じドメインの下に置く（例: rejumon.example と api.rejumon.example） | ドメインが別だと、Safari などがリフレッシュ用の Cookie を送らず、ログインがすぐ切れる | 週 12 |
| 8 | 独自ドメイン | GitHub Student Developer Pack の無料ドメイン（Name.com、Namecheap の .me 1 年分、.TECH 1 年分など）を使う | メール送信と #7 の両方で必要。学生なら初年度は無料にできる | 週 12（申請は今のうちに） |
| 9 | GitHub の設定 | リポジトリは **public**（2026-12-13 決定、decisions/0007）。main にルールセット `protect-main`（PR 経由でのみマージ、削除と force push の禁止、履歴は一直線、CI の成功を必須）をかける。マージは squash だけ。外部の人のフォークからの PR は、Actions を動かす前に承認を必要にする | public ならルールセットが無料で使え、GitHub Pro は要らない。CI の成功の必須は、CI を入れた PR のあとに追加する | 週 1（CI の必須化は週 1 の雛形の後） |
| 10 | Issue とマイルストーン | ロードマップの段階ごとにマイルストーンを作り、作業を Issue に分ける。ラベルは feature、bug、docs、chore、ai | 進み具合と遅れが一目で分かる | 週 1 |
| 11 | テストの方針 | バックエンドの権限と予算の上限は必ずテストを書く（requirements.md の 7 章、ai.md の 7 章）。テストでは Claude API を呼ばずモックにする。フロントは重要なフォームと Markdown の sanitize だけ | 個人開発で全部書くと続かない。漏れると困る所とお金がかかる所に集中する | 週 1 |
| 12 | 画面の見た目 | コードの前に主要 4 画面（ホーム、問題詳細、問題検索、小テスト）の簡単なワイヤーフレームを作り、色と文字サイズを variables.css に決める。数式が入っても読みやすい文字サイズと行間にする | CSS Modules は自由度が高い分、最初に基準がないと画面ごとに見た目がばらつく | 週 2 |
| 13 | 開発用のサンプルデータ | コマンド 1 つ（python manage.py seed）で授業・単元・数式入りの問題・解答記録が入るようにする。Claude API は呼ばない | 画面を作るたびに手で入力せず、API の費用もかけずに済む | 週 4 |
| 14 | PDF の安全対策と上限 | 拡張子だけでなく中身（先頭が `%PDF-`、pypdf で開けるか）でも確認する。1 ファイル 20MB・100 ページまで。暗号化された PDF は受け付けない。SHA-256 で同じファイルのアップロードを断る。ダウンロードは権限チェック付きの API 経由のみ | ログインしていない人が URL だけで資料を見られないようにする。上限は Claude API の制限（32MB・600 ページ）と費用から決めた | 週 4 |
| 15 | 利用規約とアカウント削除 | 公開前に簡単な利用規約とプライバシーポリシーを作る。資料が Anthropic の API に送られること、使用量を記録して費用を回収することを書く。アカウントの削除は本人の依頼で管理者が行う。消えるのはアカウント・その人の資料・解答記録・通知で、作った問題・誤り報告・使用量は残る（requirements.md の 3-6）ことも書く | 友人とはいえ他人のメールアドレスと資料を預かるため | 週 13 |
| 16 | ライセンス | MIT ライセンス（2026-12-14 決定。リポジトリ直下の LICENSE） | ライセンスがないと「コードは見られるが再利用は不可」の意味になる。MIT はポートフォリオで一般的。対象はリポジトリのコードと docs だけで、利用者がアップロードした資料や作られた問題は含まない | 決定済み |
| 17 | Claude API の呼び出し方 | 問題・単元の案・類題の作成は Batch API と 4 時間おきの定期ジョブで行う。開発中は偽物のクライアントを使い、本物の API を呼ばない。出力は構造化出力で JSON にし、保存前に検証する | 料金が半額になり、ユーザーを待たせる処理（数十秒〜数分）を Web のリクエストから切り離せる | 週 5 の前 |
| 18 | AI の予算 | 全体で月 4,000 円。使用額と見積もりの合計が 9 割に達したら新しい依頼を止める。Anthropic Console でも月の上限（例: 30 ドル）を設定する | アプリの計算がずれても、Console の上限で必ず止まるようにする | 週 5 |
| 19 | 単元の案を作るモデル | `claude-sonnet-5-5` で、問題の作成とは別の依頼にする（同じ Batch で送る）。問題は承認済みの単元から選び、なければ未分類（2026-12-12 決定） | CLAUDE.md の方針どおり。費用は資料 1 件あたり約 15 円増える（ai.md の 3-2） | 決定済み |
| 20 | GitHub Actions の実行時間 | 定期ジョブは 4 時間おき（月 約 186 回）（2026-12-12 決定） | public リポジトリでは標準のランナーが無料で、実行時間の上限がない。完成まで通常 4〜8 時間になるが、仲間内の利用なら十分。public では、60 日間コミットなどの動きがないと cron のワークフローが自動で止まるので、長期休みの後は Actions の画面で有効になっているか確かめる | 決定済み |
| 21 | PDF の保存先 | 開発中は `backend/media/`、本番は Cloudflare R2（10GB まで無料）など | 無料のサーバーは再起動でファイルが消えることが多い | 週 12 |

## 4. 次にやること

- GitHub Student Developer Pack に申請しておく（#8 の無料ドメインに使う。審査に数日かかることがある）。
- 週 1 の環境構築に入る。手順は `docs/setup.md` にまとめる。

## 参考

- [Django のダウンロードとサポート期間](https://www.djangoproject.com/download/)
- [Django REST framework（PyPI）](https://pypi.org/project/djangorestframework/)
- [Node.js のリリース一覧](https://nodejs.org/en/about/releases/)
- [PostgreSQL 17 pg_trgm](https://www.postgresql.org/docs/17/pgtrgm.html)
- [Claude API の料金](https://platform.claude.com/docs/en/about-claude/pricing)
- [Message Batches API](https://platform.claude.com/docs/en/build-with-claude/batch-processing)
- [PDF の入力](https://platform.claude.com/docs/en/build-with-claude/pdf-support)
- [構造化出力](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)
- [KaTeX](https://katex.org/)
- [vite-plugin-pwa](https://vite-pwa-org.netlify.app/)
- [GitHub Student Developer Pack](https://education.github.com/pack)
