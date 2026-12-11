# 0001 テーマを「問題データベース（レジュモン）」に変える

- 日付: 2026-12-11
- 状態: 決定

## 決めたこと

アプリのテーマを「課題の期限管理 + 授業ノートの共有（電電ポータル）」から、「授業資料の PDF から Claude API で問題を作る問題データベース（レジュモン）」に変える。

## 変えないもの

開発環境（Python 3.13 + Django 5.2 LTS + DRF、React + TypeScript + Vite、PostgreSQL 17、Docker は DB と Mailpit だけ、uv と npm、CSS Modules、simplejwt）、命名規則、フォルダの分け方の考え方。

## やめたもの

課題の期限管理と締切通知、ノート共有とコメント、授業への参加制（CourseMembership）。旧テーマのために調べた KULMS（京都大学の LMS）からの課題の取得も対象外になった。

## 影響

- `docs/requirements.md` を新テーマで書き直し、`docs/ai.md` を追加した
- `docs/designs.md` のライブラリ、フォルダ構成、決めておくことの表を直した。DB 名などは `denden` から `rejumon` にした
- ロードマップは 11 週から約 13 週になった（AI の土台と問題の自動作成の分）
