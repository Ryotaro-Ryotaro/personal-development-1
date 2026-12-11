# 電電ポータル

大学生向けの勉強ハブ。授業ごとに「課題の期限管理」と「授業ノートの共有」ができるウェブアプリ。個人開発で、まずは MVP を 11 週間で公開する。

## 主な機能（MVP）

- メールアドレスでの登録・ログイン（メール認証、パスワード再設定つき）
- 授業の登録と参加（他の人が作った同じ授業に参加できる）
- 課題の期限管理（個人用）と、締切 24 時間前のメール通知
- 授業ごとのノート共有（Markdown、PDF 添付、コメント）
- 今週の締切と新着ノートをまとめたダッシュボード

## 技術構成

| 層 | 技術 |
| --- | --- |
| フロントエンド | React + TypeScript + Vite（Node.js 24 LTS / npm）、CSS Modules |
| バックエンド | Django 5.2 LTS + Django REST framework（Python 3.13 / uv） |
| 認証 | JWT（djangorestframework-simplejwt） |
| DB | PostgreSQL 17 |
| 開発用メール | Mailpit |
| CI | GitHub Actions |

開発中は PostgreSQL と Mailpit だけを Docker で動かし、Django と React は PC 上で直接動かす。

## ドキュメント

| ファイル | 内容 |
| --- | --- |
| [docs/requirements.md](docs/requirements.md) | 何を作るか: 機能と MVP の範囲、画面、データモデル、API、認証と権限、ロードマップ、決定事項 |
| [docs/designs.md](docs/designs.md) | どう作るか: ツールとバージョン、Docker の使い方、フォルダ構成、命名規則、開発前に決めたこと |
| [CLAUDE.md](CLAUDE.md) | Claude Code 向けの要点と進め方 |
| docs/setup.md | 開発環境の作り方（週 1 で作成予定） |

2 つの設計書が食い違うときは `docs/designs.md` を優先する。

## Claude Code で開発するとき

リポジトリ直下で Claude Code を起動すると、`CLAUDE.md` が自動で読み込まれる。最初は次のように頼む。

```
CLAUDE.md と docs/requirements.md、docs/designs.md を読んで、ロードマップの週 1（環境構築）から始めて。
```

設計を変えたときは、コードと同じ PR で `docs/` と `CLAUDE.md` も更新する。

## 開発の進め方

- 作業は Issue ごとに `feature/xxx` などのブランチを切り、PR 経由で `main` にマージする
- コミットは Conventional Commits（`feat:` `fix:` `docs:` `chore:`）
- `.env` や秘密情報はコミットしない（`.env.example` だけ置く）

## 状態

設計が完了し、環境構築（週 1）の前。デプロイ先は 9 週目までに決める。
