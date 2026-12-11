# 電電ポータル 要件・機能設計

最終更新: 2026-12-11。アプリが「何をするか」（機能、画面、データ、API、認証、ロードマップ）をまとめる。開発環境・フォルダ構成・命名規則は `docs/designs.md` を参照。2 つが食い違うときは `docs/designs.md` を優先する。

## 概要

大学生が「課題の期限」と「授業ノート」を一か所で管理・共有できるウェブアプリを、React + Django REST Framework で作り、GitHub で公開・運営する。まずは MVP（最小限の完成品）を約 11 週間で公開することをゴールにする。

**アプリ名:** 電電ポータル

**ターゲット:**最初は自分と友人・同じ学科の数人で使う想定。

**解決したい課題**

* 課題の期限が LMS・シラバス・口頭連絡などに散らばり、見落とす
* 休んだ回や聞き逃した部分のノートを友人に個別に頼む必要がある
* ノートが LINE や写真フォルダに埋もれ、あとで探せない

## 機能一覧とMVP範囲

MVP は「授業を登録 → 課題の期限を管理 → 授業ごとにノートを共有」の一本道に絞る。通知や検索の高度化は MVP 公開後に回す。

| 機能 | 内容 | フェーズ |
| :---- | :---- | :---- |
| ユーザー登録・ログイン | メール + パスワード、プロフィール（大学名・学部） | MVP |
| 授業（Course）管理 | 授業名・曜日時限・教員名を登録。他ユーザーが作った同じ授業に「参加」できる | MVP |
| 課題の期限管理 | 課題の登録、期限、ステータス（未着手/進行中/提出済み）、期限順の一覧 | MVP |
| ダッシュボード | 今週締め切りの課題と、参加授業の新着ノートを1画面に表示 | MVP |
| ノート作成・共有 | Markdown で書くノート。公開範囲は「自分のみ / 授業の参加者」 | MVP |
| ノートへのコメント | 共有ノートに質問・補足を書き込む | MVP |
| ファイル添付 | PDF をノートに添付（板書写真はフェーズ2） | MVP |
| 課題の共有 | 行わない（課題は個人のみ） | 対象外 |
| 期限リマインド | 締切 24 時間前にメール通知 | MVP |
| ノート検索・タグ | タイトル・本文・タグで検索 | フェーズ2 |
| いいね・ブックマーク | 役立つノートに印を付ける | フェーズ2 |
| カレンダー表示・連携 | 月表示、Google カレンダーへの書き出し（iCal） | 将来 |
| 時間割インポート | 大学のシラバス・時間割から授業を一括登録 | 将来 |
| アカウント削除 | 自分のアカウントとデータを削除する | MVP |
| スマホ対応 PWA | ホーム画面追加、プッシュ通知 | 将来 |

## 画面構成

MVP は表の 9 画面に、メール認証とパスワード再設定の画面を加えた 11 画面。ログイン後はダッシュボードを起点に、「授業」「課題」「ノート」の 3 つのタブを行き来する構成にする。

| 画面 | URL（フロント） | 主な要素 |
| :---- | :---- | :---- |
| ランディング | / | アプリ紹介、新規登録・ログインへの導線 |
| 新規登録 / ログイン | /signup /login | メール・パスワード入力 |
| ダッシュボード | /dashboard | 今週締切の課題（期限が近い順）、参加授業の新着ノート |
| 授業一覧 | /courses | 自分の参加授業、授業の検索と参加、授業の新規作成 |
| 授業詳細 | /courses/:id | 授業情報、その授業の課題一覧とノート一覧 |
| 課題一覧 | /assignments | 期限順リスト、ステータスで絞り込み、期限切れを赤表示 |
| 課題作成・編集 | /assignments/new /assignments/:id/edit | タイトル、授業、期限、メモ、ステータス |
| ノート詳細 | /notes/:id | Markdown 表示、作成者、コメント欄 |
| ノート作成・編集 | /notes/new /notes/:id/edit | Markdown エディタ + プレビュー、授業、公開範囲 |

ヘッダーに「ダッシュボード / 授業 / 課題 / ノート / プロフィール」を常に表示し、どの画面からも 1 クリックで移動できるようにする。スマホ幅では下部タブバーに切り替える。

## データモデル

中心は Course（授業）で、課題もノートも必ずどれかの授業にぶら下がる。ユーザーと授業は CourseMembership（参加）で多対多につなぐ。

| モデル | 主なフィールド | リレーション |
| :---- | :---- | :---- |
| User | email（ログインID、unique）, display_name, university, faculty, is_email_verified, created_at | AbstractUser を拡張したカスタムユーザー。username は使わず、USERNAME_FIELD = email |
| Course | name, teacher_name, year（例: 2027）, term（前期 / 後期 / 通年 / 集中）, day_of_week（空欄可）, period（空欄可）, created_by | created_by → User |
| CourseMembership | user, course, joined_at | User ⇔ Course の多対多（unique: user+course） |
| Assignment | title, description, due_at, status（todo / doing / done）, course, owner | course → Course, owner → User |
| Note | title, body（Markdown）, visibility（private / course）, lecture_date, course, author, created_at, updated_at | course → Course, author → User |
| NoteComment | body, note, author, created_at | note → Note, author → User |

**設計メモ**

* 課題は個人のもの（owner だけが見える）で、他の人とは共有しない。締切通知の二重送信を防ぐため、Assignment に reminded_at を持たせる。
* 授業の重複作成を防ぐため、Course は name + teacher_name + year + term で検索してから作る UI にする。
* MVP で NoteAttachment（file, note。PDF のみ、1 ファイル 10MB まで）を追加する。NoteLike（user, note）と Tag はフェーズ2 で追加する。

## API設計

DRF の ViewSet + Router で REST API を作り、プレフィックスは /api/v1/ にする。一覧系はページネーション（20 件）と django-filter による絞り込みを付ける。

| メソッド | エンドポイント | 内容 |
| :---- | :---- | :---- |
| POST | /api/v1/auth/register/ | 新規登録 |
| POST | /api/v1/auth/login/ | ログイン（トークン発行） |
| POST | /api/v1/auth/refresh/ | アクセストークンの更新 |
| POST | /api/v1/auth/logout/ | ログアウト（リフレッシュトークン無効化） |
| GET / PATCH | /api/v1/users/me/ | 自分のプロフィール取得・更新 |
| GET / POST | /api/v1/courses/ | 授業の検索（?q= ?term=）・作成 |
| GET / PATCH / DELETE | /api/v1/courses/{id}/ | 授業の詳細・更新・削除（作成者のみ） |
| POST / DELETE | /api/v1/courses/{id}/membership/ | 授業への参加・退出 |
| GET | /api/v1/courses/mine/ | 自分の参加授業一覧 |
| GET / POST | /api/v1/assignments/ | 自分の課題一覧（?status= ?course= ?due_before=）・作成 |
| GET / PATCH / DELETE | /api/v1/assignments/{id}/ | 課題の詳細・更新・削除 |
| GET / POST | /api/v1/notes/ | 閲覧可能なノート一覧（?course=）・作成 |
| GET / PATCH / DELETE | /api/v1/notes/{id}/ | ノートの詳細・更新・削除（編集は作成者のみ） |
| GET / POST | /api/v1/notes/{id}/comments/ | コメント一覧・投稿 |
| DELETE | /api/v1/comments/{id}/ | コメント削除（投稿者のみ） |
| GET | /api/v1/dashboard/ | 今週締切の課題 + 新着ノートをまとめて返す |

API ドキュメントは drf-spectacular で OpenAPI を自動生成し、/api/docs/ で見られるようにする。フロントの型もこの OpenAPI から生成できる。MVP では表に加えて、メール認証、パスワード再設定、ノートへの PDF 添付のエンドポイントを追加する。

## 認証・権限

認証は djangorestframework-simplejwt の JWT を使う。アクセストークン（有効 30 分）はフロントのメモリにだけ持ち、リフレッシュトークン（有効 7 日）は httpOnly Cookie に入れて XSS で盗まれにくくする。

* ログアウト時はリフレッシュトークンをブラックリストに入れる（simplejwt の token_blacklist）
* パスワードは Django 標準のハッシュ化とバリデータをそのまま使う
* メール認証・パスワードリセットは MVP に入れる。開発中は Mailpit で送信内容を確認し、本番はメール送信サービス（Resend など）の HTTP API で送る
* CORS は django-cors-headers でフロントのドメインだけ許可する

**権限ルール**

| 対象 | 閲覧できる人 | 編集・削除できる人 |
| :---- | :---- | :---- |
| 授業 | ログイン済みの全員（検索して参加するため） | 作成者 |
| 課題 | owner 本人のみ | owner 本人のみ |
| ノート（private） | 作成者のみ | 作成者 |
| ノート（course） | その授業の参加者 | 作成者 |
| コメント | ノートを閲覧できる人 | 投稿者 |

このルールは DRF のカスタム Permission クラス（IsOwner, IsCourseMember）と get_queryset の絞り込みの両方で守る。他人の課題 ID を直接叩いても 404 が返ることをテストで確認する。

## 技術構成

フロント（React + TypeScript）とバック（Django + DRF）を完全に分け、JSON API だけでやり取りする SPA 構成にする。開発中は PostgreSQL と Mailpit だけを Docker で動かし、Django と React は PC 上で直接動かす（詳細は `docs/designs.md`）。メール送信は Resend など、PDF の保存先は Cloudflare R2 など、締切通知の定期実行は GitHub Actions を使う。

システム構成 · 3 層 + CI

| 層 | 採用技術 | 理由 |
| :---- | :---- | :---- |
| フロント | React + TypeScript + Vite | 既に習得済み。Vite は起動が速い |
| ルーティング | React Router | 画面構成の URL をそのまま表現できる |
| サーバー状態 | TanStack Query | API のキャッシュ・再取得を任せられる |
| フォーム | React Hook Form + Zod | 入力チェックを型安全に書ける |
| スタイル | CSS Modules | HTML/CSS の理解を活かす |
| バック | Python + Django + DRF | 既に習得済み |
| 認証 | djangorestframework-simplejwt | JWT の定番ライブラリ |
| API ドキュメント | drf-spectacular | OpenAPI 自動生成 |
| DB | PostgreSQL | 本番で定番。開発も Docker で同じものを使う |
| テスト | pytest-django（バック）、Vitest + Testing Library（フロント） | それぞれの標準的な選択 |
| 品質 | Ruff（Python）、ESLint + Prettier（TS） | コードの見た目を自動で揃える |
| CI | GitHub Actions | PR ごとにテストと Lint を自動実行 |
| デプロイ | 9 週目までに決める（候補: フロントは Vercel、バックは Render、DB は別の無料サービス） | 当面は無料で運用する。Render の無料 DB は 30 日で消えるため DB は別にする |

## リポジトリ構成

1 つの GitHub リポジトリに `backend/` と `frontend/` を並べるモノレポにする。フォルダの詳しい構成と命名規則は `docs/designs.md` の「2. フォルダ構成」を参照。

**GitHub 運用ルール**

* main は常に動く状態を保ち、作業は feature/機能名 ブランチ → PR → CI が通ったらマージ
* 機能やバグは GitHub Issues に書き、GitHub Projects のカンバンで進捗を管理
* コミットメッセージは Conventional Commits（feat: fix: docs:）
* .env やシークレットキーは絶対にコミットしない（.env.example だけ置く）
* README にスクリーンショット、技術構成、ローカル起動手順、公開 URL を書く

## 開発ロードマップ

週 10 時間で、11 週間かけて MVP を公開する。1 段階ずつ「動くものを main にマージ」してから次に進み、途中で止まっても手元に動くアプリが残るようにする。

| 週 | 段階 | 主な作業 |
| :---- | :---- | :---- |
| 1 | 環境構築 | Django と React の雛形、PostgreSQL と Mailpit の compose.yaml、CI、Issue とマイルストーンの作成 |
| 2〜3 | 認証 | カスタム User、JWT ログイン、新規登録時のメール認証、パスワード再設定、ログイン画面 |
| 4 | 授業 | 授業の作成・検索・参加 |
| 5〜6 | 課題の期限管理 | 課題の作成・編集・削除、期限順一覧、ダッシュボード、締切通知メール |
| 7〜8 | ノート共有 | Markdown ノート、PDF 添付、公開範囲の権限、コメント |
| 9 | 公開先の決定 | デプロイ先・DB・メール送信・PDF 保存先を決め、ドメインを取得する |
| 10 | デプロイ | 本番環境の構築、定期実行の設定、動作確認 |
| 11 | 公開 | README とスクリーンショットを整え、友人に使ってもらい感想を集める |

各段階の作業は GitHub Issues に分解し、段階ごとにマイルストーンを切る。予定より遅れたら、機能を削って公開日を守る方を優先する。

## 決定事項と検討結果

未決だった項目について、決定内容と実現性の検討をまとめる。どの方針も実現できる。ただしメール認証・締切通知メール・PDF 添付を MVP に入れたことで作業が約 30 時間増えるため、MVP 公開は 8 週から 11 週に延ばした。

| 項目 | 決定 | 検討結果 |
| :---- | :---- | :---- |
| アプリ名 | 電電ポータル | 問題なし。GitHub リポジトリ名は personal-development-1。 |
| 利用者 | 誰でも登録できる | 告知は仲間内だけなので問題なし。ノートは授業の参加者にだけ見える。 |
| メール認証・パスワード再設定 | MVP に入れる | 実現できる（約 10 時間増）。開発中は Mailpit で送信内容を確認できる。 |
| 課題 | 個人のみ。締切通知をメールで送る | 実現できる（約 8 時間増）。定期実行は GitHub Actions（private でも月 2,000 分まで無料）。送信は Resend の無料枠（1 日 100 通、月 3,000 通）で足りるが、独自ドメインが必要。 |
| ノートの添付 | PDF のアップロードのみ | 実現できる（約 10 時間増）。無料サーバーは再起動でファイルが消えるため、保存先は Cloudflare R2（10GB まで無料）などにする。 |
| CSS | CSS Modules | 普通の CSS の書き方のまま使える。デザインの表現力は Tailwind と変わらない。 |
| デプロイ・費用 | 後で決める。当面は無料で、課金機能は作らない | 未定のまま開発を始められる。9 週目までに決める（下記）。 |
| リポジトリ | まず private | 後から public に変えられる。変えると履歴も見えるため、秘密情報は最初からコミットしない。 |
| 開発時間 | 週 10 時間 | ロードマップを 11 週に修正。1〜2 月の試験期間は遅れを見込む。 |

### まだ決まっていないこと

* デプロイ先（9 週目まで）: 開発は Docker で手元に閉じているので、未定のままで作り始められる。Render の無料プランは DB が 30 日で消え、メール送信ポートも使えないため、DB とメール送信は別サービスにする前提で選ぶ。
* 独自ドメインを買うか（9 週目まで）: Resend などで自分以外にメールを送るには独自ドメインが必要で、年 1,000〜2,000 円程度かかる。メール認証と締切通知を本番で動かすには、ほぼ必須の出費になる。

