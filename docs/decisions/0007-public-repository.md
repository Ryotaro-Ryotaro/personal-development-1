# 0007 リポジトリを public にする

- 日付: 2026-12-13
- 状態: 決定（designs.md の #9）

## 決めたこと

GitHub のリポジトリ（personal-development-1）を public のままにする。アプリ自体は招待制のままで、一般公開はしない。

## 理由

- ルールセット（main の保護）が、GitHub Pro なしで無料で使える
- GitHub Actions の標準のランナーが無料で、実行時間の上限がない（定期ジョブと CI を気にせず動かせる）
- 最初の完成品として、ほかの人がコードを読めるほうがポートフォリオになる

## 守ること

- 秘密（API キー、DB の接続先など）は `.env` と GitHub の Environment `production` の Secrets にだけ置く。push 保護（secret scanning）は有効にしてある。もし秘密を push してしまったら、履歴から消すのではなく、キーを無効にして作り直す
- 授業資料の PDF、そこから作った問題、利用者の個人情報は、コード・サンプルデータ・テスト・スクリーンショット・Issue・PR・Actions のログに入れない
- 外部の人のフォークからの PR は、Actions を動かす前に承認を必要にする
- MIT ライセンスの LICENSE を付ける（2026-12-14、designs.md の #16）

## 影響

- designs.md の #9（GitHub の設定）、#16（ライセンス）、#20（Actions の実行時間）を直した
- 外部の人のフォークからの PR は、すべて承認が必要な設定（all_external_contributors）にした（2026-12-14）
- 定期ジョブは、60 日間リポジトリに動きがないと自動で止まる。長期休みの後に確かめる
