# Studia

理系の大学生が、テスト勉強のときに単元で検索して学習ページを読める、仲間内向けのウェブアプリ。授業資料を書き直した学習ページを「教科 > 単元 > テーマ」の 3 段に整理し、各ページの最後に確認問題を置く。個人開発の最初の作品。

## 主な機能（第 1 段階）

- 招待制のアカウント（管理者がアカウントを作り、招待メールで本人がパスワードを設定）
- 教科（回生・学期・分野）、単元、テーマの 3 段の一覧と、パンくずでの移動
- Markdown + 数式（KaTeX）の学習ページと、「答えを見る」で開く確認問題
- 教科名、単元名、テーマ名、本文の部分一致検索
- スター（付けた数は全員に見え、誰が付けたかは本人だけが分かる）と、スターの数での並び替え
- コメントと返信（指摘や誤植の報告）、管理者へのメール通知
- 前回ホームを見たとき以降の新規・更新ページを知らせる掲示板
- 管理者専用の編集画面（プレビューつき、数式のエラーがあると公開できない）
- スマホのホーム画面や PC に追加できる PWA
- 利用規約とプライバシーポリシーの画面（ログインしなくても読める）

## 技術構成

| 層 | 技術 |
| --- | --- |
| フロントエンド | React + TypeScript + Vite（Node.js 24 LTS / npm）、CSS Modules、KaTeX、PWA |
| バックエンド | Django 5.2 LTS + Django REST framework（Python 3.13 / uv） |
| 認証 | JWT（djangorestframework-simplejwt）、招待制 |
| DB | PostgreSQL 17（日本語の部分一致検索に pg_trgm） |
| 開発用メール | Mailpit |
| CI | GitHub Actions（Ruff・pytest・本番の設定の点検、ESLint・型チェック・Vitest・ビルド、Docker のビルド） |
| 本番 | Render の無料のサービス 1 つ（Docker。Django が API と画面の両方を配る）、Neon（PostgreSQL 17）、Backblaze B2（図）、Gmail（Google Apps Script を中継にして送る）。独自ドメインとクレジットカードは使わない |

開発中は PostgreSQL と Mailpit だけを Docker で動かし、Django と React は PC 上で直接動かす。手順は [docs/setup.md](docs/setup.md)。

アプリは招待制で、仲間内だけで使う。本番の URL はこのリポジトリには書かない。

## ドキュメント

| ファイル | 内容 |
| --- | --- |
| [CLAUDE.md](CLAUDE.md) | 何を作るか（機能、決定事項）と、Claude Code 向けの進め方。**現在の正** |
| [docs/requirements.md](docs/requirements.md) | 何を作るかの詳細: 主な流れ、画面、データモデル、API、権限、通知、開発の手順（ステップと Issue） |
| [docs/designs.md](docs/designs.md) | どう作るか: ツールとバージョン、Docker、ライブラリ、フォルダ構成、命名規則、デザインの基準、開発前に決めること |
| [docs/content-guide.md](docs/content-guide.md) | 学習ページの本文の書き方と、PDF からページを作る手順 |
| [docs/setup.md](docs/setup.md) | 開発環境の作り方、テスト、PWA の確かめ方、本番（Render）の作り方 |
| [docs/decisions/](docs/decisions/) | 迷って決めたことの記録（1 件 1 ファイル） |

## Claude Code で開発するとき

リポジトリ直下で Claude Code を起動すると、`CLAUDE.md` が自動で読み込まれる。作業は Issue 単位で頼む。

```
CLAUDE.md と docs を読んで、Issue #番号 を実装して。確認が必要な点があれば質問して。
```

学習ページを作るときは、書き直した資料の PDF を渡し、`docs/content-guide.md` の形式で書き起こしてもらう（PDF はリポジトリの外に置く）。

## 開発の進め方

- 第 1 段階は 11 のステップ（[マイルストーン](https://github.com/Ryotaro-Ryotaro/personal-development-1/milestones)）と Issue に分けてある。一覧は `docs/requirements.md` の 9 章
- 作業は Issue ごとに `feature/xxx` などのブランチを切り、PR 経由で `main` にマージする。PR の本文に `closes #番号` を書く
- コミットは Conventional Commits（`feat:` `fix:` `docs:` `chore:`）
- `.env` や秘密情報はコミットしない（`.env.example` だけ置く）。学習ページの本文や資料もリポジトリに入れない

## 状態

- 2026-12-17: テーマを一新（`docs/decisions/0008-theme-renewal.md`）し、実装の手順をマイルストーンと Issue に分けた
- 2026-12-18: アプリ名を Studia に決定（`docs/decisions/0011-app-name.md`）。第 1 段階（MVP）の機能をすべて実装した
- 2026-12-21: 本番（Render・Neon・Backblaze B2・Gmail）を作り、ログイン・メール・図を確かめた（`docs/decisions/0012-deploy.md`）。利用規約とプライバシーポリシーを追加した
- 次: 最初の教科のテーマを入れ、スマホでホーム画面への追加を確かめ、友人を招待する（ステップ 11 の #42）
