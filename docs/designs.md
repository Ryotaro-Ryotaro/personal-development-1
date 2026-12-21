# Studia 詳細設計（開発環境と構成）

最終更新: 2026-12-17。アプリを「どう作るか」（ツールとバージョン、Docker、ライブラリ、フォルダ構成、命名規則、デザインの基準、開発前に決めること）をまとめる。何を作るかは `CLAUDE.md` と `docs/requirements.md`、学習ページの本文の書き方は `docs/content-guide.md` を参照。バージョンは 2026 年 12 月時点の公式情報で確認した。

2026-12-17 にテーマを「AI が問題を作る問題データベース（レジュモン）」から「単元別の学習ページ集」に一新した（decisions/0008）。開発環境（言語、バージョン、Docker、命名規則、フォルダの分け方の考え方）は変えず、ライブラリ、フォルダの中身、決めておくことを新しいテーマに合わせて書き直した。Claude API、PDF のアップロード、定期ジョブに関するものはすべて消した。

## 結論

- Docker は PostgreSQL と Mailpit だけに使い、Django と React は PC 上で直接動かす。
- Python 3.13 + Django 5.2 LTS、Node.js 24 LTS、PostgreSQL 17 で固定する。Python のパッケージ管理は uv、フロントは npm。
- スタイルは CSS Modules。コンポーネントごとに `.tsx` と `.module.css` を分ける。
- 新しく使うのは、Markdown と数式の表示（react-markdown、KaTeX）、アイコン（Material Symbols）、PWA。どれも入れる前に開発者の了承を取る（CLAUDE.md の方針）。
- アプリから外部の有料 API は呼ばない。費用は公開先の無料枠だけで済ませる。
- フォルダは「バックは Django アプリ単位、フロントは機能（feature）単位」で分ける。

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

VS Code の拡張機能: Python、Pylance、Ruff、ESLint、Prettier、Docker、GitLens（任意）、EditorConfig、CSS Modules（任意。`styles.xxx` の補完が効く）。

### 1-2. Docker の使い方

Docker で動かすのは「自分で書かないサーバー」だけにする。自分で書く Django と React は PC 上で直接動かす。

| サービス      | 動かし方                                   | 理由                                                                                             |
| :------------ | :----------------------------------------- | :----------------------------------------------------------------------------------------------- |
| PostgreSQL 17 | Docker                                     | インストール不要で、本番と同じ DB で開発できる。消して作り直すのもコマンド 1 つ                  |
| Mailpit       | Docker                                     | Django が送ったメール（招待、パスワード再設定、コメントの知らせ）を、ブラウザ（http://localhost:8025）で確認できる。本物のメールは送られない |
| Django        | PC 上（uv run python manage.py runserver） | エラーの原因が Docker の設定かコードかで迷わない。デバッグや補完がそのまま効く                   |
| React（Vite） | PC 上（npm run dev）                       | 同上。ファイル保存時の自動更新も速い                                                             |

compose.yaml（リポジトリ直下）の中身は次の 2 サービスだけになる。DB のデータは名前付きボリュームに保存するので、コンテナを止めても消えない。検索に使う pg_trgm は公式の postgres イメージに最初から入っていて、マイグレーションで有効にするだけでよい。

```yaml
services:
  db:
    image: postgres:17
    environment:
      POSTGRES_DB: studia
      POSTGRES_USER: studia
      POSTGRES_PASSWORD: studia
    ports: ["5432:5432"]
    volumes: [pgdata:/var/lib/postgresql/data]
  mailpit:
    image: axllent/mailpit
    ports: ["1025:1025", "8025:8025"]
volumes:
  pgdata:
```

開発中、フロント（localhost:5173）からの /api へのリクエストは Vite のプロキシで Django（localhost:8000）に転送する。こうするとブラウザから見て同じ場所への通信になり、Cookie や CORS で悩まずに済む。

開発中の図の画像は `backend/media/` に保存する（.gitignore 済み）。本番は Cloudflare R2 などに保存する（#15）。

### 1-3. バックエンドのライブラリ

「了承」は、CLAUDE.md の方針により、入れる前に理由を説明して開発者の了承を取るもの。

| ライブラリ                         | 用途                                                                       | 入れる時期 | 了承 |
| :--------------------------------- | :------------------------------------------------------------------------- | :--------- | :--- |
| Django 5.2（LTS）                  | 本体。2028 年 4 月までセキュリティ修正が出る                               | 週 1       |      |
| djangorestframework                | REST API                                                                   | 週 1       |      |
| django-environ                     | .env から設定を読む（SECRET_KEY、DB の接続先、メールの設定など）           | 週 1       |      |
| psycopg（binary）                  | PostgreSQL への接続                                                        | 週 1       |      |
| django-cors-headers                | 本番でフロントとドメインが分かれたときの CORS 設定                         | 週 1       |      |
| drf-spectacular                    | API ドキュメント（OpenAPI）の自動生成                                      | 週 1       |      |
| pytest、pytest-django、factory-boy | テストとテストデータ作成                                                   | 週 1       |      |
| Ruff                               | Lint と整形                                                                | 週 1       |      |
| djangorestframework-simplejwt      | JWT 認証                                                                   | 週 2       |      |
| Pillow                             | 図の画像の検査（本当に画像か、大きさ）。Django の ImageField に必要        | 週 6       | 要   |
| django.contrib.postgres（標準）    | pg_trgm による日本語の部分一致検索（追加のインストールは不要）             | 週 8       |      |
| django-storages（S3）、boto3       | 本番の画像の保存先（Backblaze B2。S3 と同じ使い方）。開発中は PC のフォルダに保存 | 週 11      |      |
| whitenoise                         | 本番で Django がビルドした React の画面（静的ファイル）を配る（decisions/0012）。2026-12-18 了承 | 週 11      | 要   |
| gunicorn                           | 本番で Django を動かす Web サーバー（開発用の runserver は本番では使えない）。2026-12-18 了承 | 週 11      | 要   |

定期ジョブや Celery などの裏の処理は使わない。メールはリクエストの中で、保存が確定してから送る（`transaction.on_commit`）。

### 1-4. フロントエンドのライブラリ

| ライブラリ                                | 用途                                                                               | 入れる時期 | 了承 |
| :---------------------------------------- | :--------------------------------------------------------------------------------- | :--------- | :--- |
| React、React DOM、TypeScript、Vite        | 本体                                                                               | 週 1       |      |
| React Router                              | 画面の切り替え（URL と画面の対応）                                                 | 週 1       |      |
| Vitest、Testing Library                   | テスト                                                                             | 週 1       |      |
| ESLint、Prettier                          | Lint と整形                                                                        | 週 1       |      |
| TanStack Query                            | API データの取得・キャッシュ・再取得（新着の掲示板の結果を覚えておくのにも使う）   | 週 2       |      |
| React Hook Form、Zod、@hookform/resolvers | フォームと入力チェック                                                             | 週 2       |      |
| openapi-typescript                        | Django の OpenAPI から TypeScript の型を自動生成する。API とフロントの型ずれを防ぐ | 週 2       |      |
| @material-symbols/svg-400                 | Material Symbols のアイコンを SVG で使う。使うアイコンだけを `components/Icon/icons.ts` で取り込むので、全アイコン入りのフォント（数 MB）を読み込まずに済み、PWA でもオフラインで表示できる（2026-12-17、フォント版の material-symbols から変更） | 週 5       | 要   |
| react-markdown、remark-gfm、rehype-sanitize | 本文と確認問題の Markdown 表示。gfm で表、sanitize で危険な HTML を除去する       | 週 6       | 要   |
| katex、remark-math、rehype-katex          | 数式（LaTeX）の表示と、編集画面での数式のエラーの検出                              | 週 6       | 要   |
| vite-plugin-pwa                           | PWA（ホーム画面への追加、マニフェスト、Service Worker）                            | 週 10      | 要   |

PWA の Service Worker は画面のファイル（HTML、JS、CSS、フォント）だけをキャッシュし、API の応答と図の画像はキャッシュしない。ログアウトした後や、別の人が同じ端末を使ったときに、前の人のデータが残らないようにするため。

PWA の設定は `vite.config.ts` の `VitePWA` にまとめる（2026-12-18、#38）。

- manifest: 名前は Studia、`display: standalone`、白の背景。アイコンは 192px と 512px（`any`）、512px（`maskable`。形に切り抜かれても欠けないよう白で全面を塗る）、iPhone 用の 180px（`apple-touch-icon`）、タブ用の `favicon.svg`
- アイコンは開発者が用意した画像の寸法と色から描き直したもの。`frontend/scripts/make_icons.py` で作り直せる（decisions/0011）
- 新しい版は次に開いたときに自動で入れ替える（`registerType: 'autoUpdate'`）
- 起動したときにサーバーへつながらなければ、ログイン画面ではなく「インターネットにつながっていません」と出し、つながったら読み込み直す
- Service Worker は開発中（`npm run dev`）には動かない。確かめるときは `npm run build` と `npm run preview` を使う（docs/setup.md）
- スマホの「ホーム画面に追加」は https が要るので、本番を作ってから確かめる（#42）

**サーバーの起動を待つ（#83）**: 本番の Render の無料のサービスは、15 分使われないと止まり、起き直すのに約 1 分かかる（decisions/0012）。すべての API の通信は `api/waking.ts` の `fetchWaitingForServer()` を通す。

- 3 秒以上かかっている通信があれば、画面の上に「サーバーを起動しています。しばらく使われていなかったため、1 分ほどかかることがあります（○秒）」と出す（`ServerWaitingNotice`。起動時のログインの確認中も出す）
- 起動中の応答（502・503、API なのに HTML）は 3 秒おきにやり直す。90 秒を過ぎたらやめ、起動時なら「サーバーにつながりませんでした」と「もう一度試す」を出す
- 書き込み（GET 以外）は、例外（届いたか分からない）と 504 ではやり直さない。二重に書き込まないため

TypeScript は 6.0 系に固定する。Vite の雛形は TypeScript 7 と oxlint を入れるが、ESLint の TypeScript 対応（typescript-eslint）が 6.0 までにしか対応していないため（2026-12 時点）。typescript-eslint が 7 に対応したら上げる。型チェックは `npm run typecheck`（`tsc -b`）で行う。

API の型は `npm run gen:api` で作る（Django の OpenAPI のスキーマから `src/api/schema.d.ts` を作り、コミットする）。openapi-typescript は TypeScript 5 にしか対応していないので、package.json には入れず、このコマンドの中で `npx openapi-typescript@7` として呼ぶ。API を変えた PR では、このコマンドで型も作り直す。

API の通信は axios を使わず、ブラウザ標準の fetch に薄いラッパー（api/client.ts）をかぶせる。トークンの付与と 401 時の再取得をここ 1 か所にまとめる。

Markdown と数式の表示は `components/Markdown/` の 1 か所にまとめ、テーマのページと編集画面のプレビューで同じ部品を使う（プレビューと本番の表示がずれないようにする）。rehype-sanitize と rehype-katex を並べる順番と、許可するクラス名の設定で数式が消えることがあるので、実装するときに公式の説明で確かめ、危険な HTML（`<script>` や `onerror`）が消えることと、数式が表示されることの両方をテストで確認する。

**数式を文字化けさせないための決まり**

- KaTeX の CSS とフォントは npm のパッケージから読み込み、CDN を使わない（ネットワークや PWA のキャッシュの状態で数式のフォントが欠けないようにする）
- 編集画面では、保存の前に本文と確認問題のすべての数式を `katex.renderToString(式, { throwOnError: true })` で試し、1 つでもエラーがあれば、どの式がなぜ失敗したかを出して保存を止める
- テーマのページでは `throwOnError: false` にし、万一エラーがあっても画面全体は壊さない
- 数式の検査（`lib/math.ts`）は、表示と同じ remark-math で数式を見つけ（unified と remark-parse を直接使う。どちらも react-markdown が使っているもの）、数式の中の全角の文字（`unicodeTextInMathMode`）もエラーにする
- 取り込み（`import_topics`）の前の確かめ（`lib/importCheck.ts`、`frontend/scripts/check-math.ts`）も、同じ `findMathErrors` を使う。スクリプトは Node 24 で TypeScript のまま動かす（型を取り除いて実行する Node の機能）
- ファイル、DB、API はすべて UTF-8。DB は PostgreSQL の既定（UTF8）のまま作る
- 日本語の文字はシステムのフォント（ヒラギノ、游ゴシック、Noto Sans JP など）を並べて指定し、Web フォントは読み込まない

## 2. フォルダ構成

バックエンドは Django の「アプリ」単位、フロントエンドは「機能（feature）」単位で分ける。

### 2-1. 全体

```
personal-development-1/
├── backend/                 Django（API サーバー）
├── frontend/                React（画面）
├── docs/
│   ├── designs.md           開発環境と構成（このファイル）
│   ├── requirements.md      要件・機能設計（機能、画面、データ、API、権限、開発の手順）
│   ├── content-guide.md     学習ページの本文の書き方と、PDF からページを作る手順
│   ├── apps-script/mail.gs  本番のメールの中継（Google Apps Script。管理者の Google アカウントに置く）
│   ├── setup.md             開発環境の作り方（#10 で作成）
│   └── decisions/           設計で迷って決めたことの記録（1 件 1 ファイル）
├── .github/
│   ├── workflows/
│   │   └── ci.yml           PR ごとにテストと Lint
│   ├── ISSUE_TEMPLATE/
│   ├── dependabot.yml       依存ライブラリの更新の PR を週 1 回作る
│   └── pull_request_template.md
├── .claude/skills/import-topics/  書き起こしたテーマを本番に下書きとして取り込むスキル（/import-topics）
├── compose.yaml             PostgreSQL と Mailpit
├── .editorconfig            改行や文字コードをエディタ間でそろえる
├── .gitignore
├── CLAUDE.md                Claude Code への説明（何を作るか、決定事項）
├── LICENSE                  MIT ライセンス
└── README.md
```

### 2-2. バックエンド

```
backend/
├── config/                  プロジェクト全体の設定
│   ├── settings/
│   │   ├── base.py          共通設定
│   │   ├── local.py         開発用（DEBUG=True、Mailpit、画像は PC に保存）
│   │   ├── production.py    本番用（DEBUG=False、B2、本番のメール）
│   │   └── remote.py        PC から本番の DB と B2 につなぐ（取り込み用。値は .env.local）
│   ├── urls.py              /api/v1/ 以下を各アプリに振り分け
│   ├── asgi.py
│   └── wsgi.py
├── core/                    複数アプリで使う共通部品
│   ├── pagination.py
│   ├── permissions.py       IsAdmin、IsAuthorOrAdmin など
│   └── emails.py            メール送信の共通処理
├── accounts/                ユーザー・招待・認証・アカウントの削除
│   ├── models.py            User
│   ├── serializers.py
│   ├── views.py             ログイン、招待の受け付け、パスワード再設定、me、削除
│   ├── services.py          招待メールの送信、アカウントの削除（スターとコメントの後始末を含む）
│   ├── urls.py
│   ├── admin.py             「招待メールを送る」操作。管理画面からの削除も services.py を通す
│   ├── tests/
│   └── migrations/
├── catalog/                 分野・教科・単元（Field、Subject、Unit）。作成と編集は管理画面
├── topics/                  テーマ・確認問題・図・スター・検索・新着
│   ├── models.py            Topic、CheckQuestion、TopicImage、Star
│   ├── services.py          テーマの保存（最終更新日時の判定）、新着の計算
│   ├── importer/            書き起こしたテーマの取り込み（import_topics コマンドが使う）
│   ├── search.py            pg_trgm を使った検索
│   └── views/               閲覧用と編集用（管理者）を分ける
├── comments/                コメントと返信、管理者へのメール
├── templates/emails/        メール本文のテンプレート
├── media/                   開発中の画像の保存先（コミットしない）
├── conftest.py              pytest の共通設定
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
│   │   │   ├── components/  この機能だけで使う部品（部品ごとに .tsx と .module.css）
│   │   │   └── pages/       LoginPage.tsx、InvitePage.tsx など
│   │   ├── home/            検索欄、新着の掲示板、教科の一覧と絞り込み
│   │   ├── catalog/         教科のページ、単元のページ
│   │   ├── topics/          テーマのページ、確認問題、スター
│   │   ├── search/          検索結果
│   │   ├── stars/           スターの一覧
│   │   ├── comments/        コメントと返信
│   │   ├── editor/          管理者の編集画面（プレビュー、数式のチェック、図のアップロード）
│   │   └── settings/        表示名、パスワード、アカウントの削除
│   ├── components/          全体で使う部品
│   │   ├── Button/
│   │   │   ├── Button.tsx
│   │   │   └── Button.module.css
│   │   ├── Header/
│   │   ├── Breadcrumbs/     パンくず
│   │   ├── Icon/            Material Symbols の SVG を出す部品（使うアイコンは icons.ts に足す）
│   │   ├── SortToggle/      標準の順／スターが多い順
│   │   ├── Markdown/        Markdown + KaTeX の表示（sanitize もここ）
│   │   └── AuthImage/       トークン付きで画像を取り、Blob の URL で表示
│   ├── styles/
│   │   ├── reset.css
│   │   ├── variables.css    グレーの段階・余白・文字サイズの CSS 変数（3 章）
│   │   └── global.css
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
| Django アプリ名 | 英小文字。原則は複数形（catalog のように複数形が不自然なものはそのまま） | accounts、topics、catalog |
| モデル名 | 単数形の PascalCase | Subject、CheckQuestion |
| Python の変数・関数・フィールド | snake_case | content_updated_at、delete_account |
| 選択肢の値（choices） | 英小文字の snake_case。画面の表示名は日本語 | draft（下書き）、full_year（通年） |
| API の URL | 英小文字の複数形、単語はハイフン | /api/v1/topics/、/api/v1/topic-images/ |
| API の JSON のキー | snake_case のまま（フロントでも変換しない） | {"star_count": 3} |
| React コンポーネント | PascalCase。ファイル名も同じ | TopicCard.tsx |
| ページ | 末尾に Page | TopicPage.tsx |
| フック | use から始める camelCase | useTopic |
| CSS Modules | `コンポーネント名.module.css` を同じフォルダに置き、`import styles from './Button.module.css'` で読む。クラス名は camelCase で、`className={styles.primaryButton}` と書く。素のクラス名の文字列（`className="button"`）は書かない | Button.module.css の .primaryButton |
| 環境変数 | 英大文字の snake_case | EMAIL_HOST、FRONTEND_URL |
| ブランチ | 種類/内容 | feature/topic-search、fix/login-error |
| コミット | Conventional Commits、本文は日本語でよい | feat: テーマの検索画面を追加 |

CSS Modules はビルドのときにクラス名を「`Button_primaryButton__a1b2c`」のような一意の名前に変えるので、別のコンポーネントで同じ `.title` を使っても被らない。グローバルに効かせるのは `src/styles/` の 3 ファイルだけにする。

## 3. デザインの基準

CLAUDE.md の「デザインの基準」を CSS 変数に落としたもの。画面を作る前（週 5）に `src/styles/variables.css` を作り、コンポーネントの CSS では必ず変数を使う。

```css
:root {
  /* 余白と大きさ: 8 の倍数 */
  --space-1: 8px;
  --space-2: 16px;
  --space-3: 24px;
  --space-4: 32px;
  --space-5: 40px;
  --space-6: 48px;
  --space-8: 64px;

  /* 白黒の濃淡。強弱はこの段階で表す */
  --gray-0: #ffffff;  /* 背景 */
  --gray-1: #f5f5f5;  /* 薄い背景（コードや数式のブロック、選択中） */
  --gray-2: #e0e0e0;  /* 区切り線 */
  --gray-4: #9e9e9e;  /* 補足の文字（日時、件数） */
  --gray-6: #616161;  /* 2 番目に強い文字 */
  --gray-9: #111111;  /* 本文と見出し */

  /* 文字（行の高さも 8 の倍数に合わせる） */
  --font-sans: system-ui, "Hiragino Sans", "Yu Gothic UI", "Noto Sans JP", sans-serif;
  --font-mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;  /* 編集画面の入力欄 */
  --text-sm: 14px;  --leading-sm: 24px;
  --text-md: 16px;  --leading-md: 32px;
  --text-lg: 20px;  --leading-lg: 32px;
  --text-xl: 24px;  --leading-xl: 40px;

  --radius: 8px;
  --border: 1px solid var(--gray-2);  /* 区切り線 */
  --content-width: 720px;  /* 本文の最大幅。数式の入った長い行も読める幅 */
  --form-width: 400px;     /* ログインなどのフォームの最大幅 */
  --wide-width: 1440px;    /* 編集画面（入力とプレビューを左右に並べる）の最大幅 */
  --control-height: 48px;  /* ボタンと入力欄の高さ（指で押しやすい大きさ） */
}
```

- **色:** 白と黒とグレーだけ。リンクやボタンも色を付けず、濃さ、下線、太さで区別する。押せる部分は、マウスを乗せたときと押したときに背景のグレーを 1 段濃くする
- **文字の左端:** 余白は外側の要素（ページやリスト）に付け、ボタンやリンクの中の文字が本文の左端と一直線に並ぶようにする。アイコン付きのボタンは、アイコンの左端をそろえる
- **カード:** 影を使わない。一覧の項目は、`--gray-2` の 1px の線と余白で区切る
- **見出し:** ページのタイトルは 1 つだけ。「一覧」「詳細」のような説明の見出しは付けない
- **スマホ:** 幅 640px 未満では 1 列。左右の余白は `--space-2`
- **ダークモード:** 第 1 段階では作らない

## 4. 開発前に決めておくこと

「週 1 の前」の項目は、あとから変えるとデータベースや大量のコードを作り直すことになるもの。残りは該当する週までに決めればよい。週の番号と、ステップ・Issue との対応は requirements.md の 9 章。

| # | 項目 | 決定事項 | 理由 | 期限 |
| :---- | :---- | :---- | :---- | :---- |
| 1 | Docker の範囲 | PostgreSQL と Mailpit だけ | 1-2 の通り | 週 1 の前 |
| 2 | ログイン ID | メールアドレスでログイン。username は持たず、表示名（display_name）を持つ。アカウントは管理者だけが作る | Django は最初のマイグレーションの後にユーザーモデルを変えるのが非常に難しい。#11 で、最初の migrate より前に作る | 週 1 の前 |
| 3 | 時刻の扱い | DB には UTC で保存（USE_TZ=True）、画面は日本時間で表示（TIME_ZONE は Asia/Tokyo、フロントでも日本時間に直す） | 最終更新日時や新着が日本の時刻とずれないようにするため | 週 1 の前 |
| 4 | 言語 | 画面もエラーメッセージも日本語のみ（LANGUAGE_CODE=ja） | 利用者が日本の学生だけのため | 週 1 の前 |
| 5 | API の形 | /api/v1/、JSON は snake_case、エラーは DRF 標準の形。ページ分け（20 件ずつ）は検索結果、スターの一覧、編集画面のテーマの一覧だけ（requirements.md の 6 章） | フロントとバックで約束を先にそろえておく | 週 1 の前 |
| 6 | 教科の持ち方 | 回生（1〜4 の整数）、学期（前期・後期・通年・集中）、分野（別のテーブル）、読みがなを別のフィールドで持つ | 並べ替えと絞り込みがしやすい。漢字の名前のままでは、DB はあいうえお順に並べられない | 週 1 の前 |
| 7 | 本番でのログインの保ち方 | Django から React の画面も配信し、画面と API を同じ URL にする（2026-12-18 決定、decisions/0012） | ドメインが別だと、Safari などがリフレッシュ用の Cookie を送らず、ログインがすぐ切れる | 決定済み |
| 8 | 独自ドメイン | 使わない。Render の `https://<サービス名>.onrender.com` を使う（decisions/0012） | #7 の方法なら独自ドメインがなくても同じ URL になり、https も自動で付く | 決定済み |
| 9 | GitHub の設定 | リポジトリは **public**（2026-12-13 決定、decisions/0007）。main にルールセット `protect-main`（PR 経由でのみマージ、削除と force push の禁止、履歴は一直線、CI の成功を必須）をかける。マージは squash だけ。外部の人のフォークからの PR は、Actions を動かす前に承認を必要にする | public ならルールセットが無料で使え、GitHub Pro は要らない。CI の成功の必須は、CI を入れた PR のあとに追加する | 週 1（CI の必須化は週 1 の雛形の後） |
| 10 | Issue とマイルストーン | 第 1 段階を 11 のステップ（マイルストーン）に分け、作業を Issue #7〜#42 に分けた（2026-12-17、requirements.md の 9 章）。ラベルは feature、bug、docs、chore | 進み具合と遅れが一目で分かる | 決定済み |
| 11 | テストの方針 | バックエンドの権限は必ずテストを書く（requirements.md の 7 章）。フロントは Markdown と数式の表示（sanitize、数式のエラーの検出）と重要なフォームだけ | 個人開発で全部書くと続かない。漏れると困る所に集中する | 週 1 |
| 12 | 画面の見た目 | コードの前に主要 4 画面（ホーム、単元、テーマ、編集画面）の簡単なワイヤーフレームを作り（#21）、3 章の変数で作る | CSS Modules は自由度が高い分、最初に基準がないと画面ごとに見た目がばらつく | 週 5 |
| 13 | 開発用のサンプルデータ | コマンド 1 つ（python manage.py seed）で、分野・教科・単元・数式と図入りのテーマ・確認問題・スター・コメントが入るようにする。中身は自作のダミーの文章にする | 画面を作るたびに手で入力せずに済む。リポジトリは public なので本物の学習ページは入れない | 週 4 |
| 14 | 画像の安全対策と上限 | PNG、JPEG、WebP だけ。1 枚 5MB まで。Pillow で本当に画像か確かめる。SVG は受け付けない（中にスクリプトを書けるため）。配信は権限チェック付きの API 経由のみ | ログインしていない人が URL だけで図を見られないようにする | 週 6 |
| 15 | 画像の保存先 | 開発中は `backend/media/`、本番は Backblaze B2（10GB まで無料、カード不要）（decisions/0012） | Render の無料のサービスにはディスクがなく、再起動でファイルが消える。R2 は無料でもカードの登録が要る | 決定済み |
| 16 | ライセンス | MIT ライセンス（2026-12-14 決定。リポジトリ直下の LICENSE） | 対象はリポジトリのコードと docs だけで、学習ページの本文や図は含まない | 決定済み |
| 17 | 利用規約とアカウント削除 | 公開前に簡単な利用規約とプライバシーポリシーを作る。預かる情報（メールアドレス、表示名、スター、コメント）と、アカウントを消したときに消えるもの（requirements.md の 3-6）を書く | 友人とはいえ他人のメールアドレスを預かるため | 週 12 |
| 18 | 本番のメール | 開発者の Gmail から、Google Apps Script のウェブアプリを HTTPS で中継にして送る（`core/mail_backends.py`、`docs/apps-script/mail.gs`）。URL と合言葉は環境変数にだけ置く（decisions/0014。最初の Gmail の SMTP は、Render の無料プランが SMTP を通さないため使えなかった） | 送るのは招待、パスワード再設定、コメントの知らせだけで、1 日数十通もない。Resend は独自ドメインが必要 | 決定済み（2026-12-21 に変更） |

## 5. 次にやること

- ステップ 01（開発環境）の Issue #8 から順に進める。開発環境の作り方は #10 で `docs/setup.md` にまとめる。
- アプリ名は Studia に決まった（2026-12-18、decisions/0011）。

## 参考

- [Django のダウンロードとサポート期間](https://www.djangoproject.com/download/)
- [Django REST framework（PyPI）](https://pypi.org/project/djangorestframework/)
- [Node.js のリリース一覧](https://nodejs.org/en/about/releases/)
- [PostgreSQL 17 pg_trgm](https://www.postgresql.org/docs/17/pgtrgm.html)
- [KaTeX](https://katex.org/)
- [Material Symbols（Google Fonts）](https://fonts.google.com/icons)
- [vite-plugin-pwa](https://vite-pwa-org.netlify.app/)
- [Render の無料プラン](https://render.com/docs/free)
- [Neon の無料プラン](https://neon.com/faqs/free-plan-limits-and-quotas)
- [Cloudflare R2 の料金](https://developers.cloudflare.com/r2/pricing)
- [GitHub Student Developer Pack](https://education.github.com/pack)
