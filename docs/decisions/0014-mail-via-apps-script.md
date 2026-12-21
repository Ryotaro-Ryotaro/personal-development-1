# 0014 本番のメールは、Google Apps Script を中継にして Gmail から送る

- 日付: 2026-12-21
- 状態: 決定（#106）。0012 のメール（Gmail の SMTP）を置き換える

## 起きたこと

本番で招待メールを送ろうとすると、管理画面が 500 になった。Render の無料のウェブサービスは、2025 年 9 月から、外へのメールの通信（SMTP、ポート 25・465・587）を通さない。Gmail の SMTP（ポート 587）につながらず、待ちきれずに失敗していた。パスワード再設定のメールとコメントの知らせも、同じ理由で送れていなかった。0012 を決めたときに、この制限を見落としていた。

## 決めたこと

| 項目 | 決定 |
| :-- | :-- |
| 送り方 | 開発者の Google アカウントに、Google Apps Script のウェブアプリ（`docs/apps-script/mail.gs`）を置く。Django は HTTPS（ポート 443）で「このメールを送って」と頼み、Apps Script が Gmail から送る |
| 送り主 | 今までどおり開発者の Gmail（名前は「Studia」） |
| 守り | ウェブアプリは URL を知っていれば誰でも呼べるので、合言葉（Render の `APPS_SCRIPT_MAIL_SECRET` と、スクリプトのプロパティ `STUDIA_MAIL_SECRET`）が合う頼みだけを送る。1 回の宛先は 5 件まで |
| Django の部品 | `core/mail_backends.py` の `AppsScriptEmailBackend`。Python に標準である `urllib` で送り、新しいライブラリは入れない |
| 環境変数 | `APPS_SCRIPT_MAIL_URL`・`APPS_SCRIPT_MAIL_SECRET`・`CONTACT_EMAIL`（問い合わせ先と送り主の表示）。`EMAIL_HOST_USER`・`EMAIL_HOST_PASSWORD`（Gmail のアプリ パスワード）は使わない |
| 開発中 | 今までどおり Mailpit（SMTP）。手元からは SMTP で送れる |

## 理由

- Render が止めているのは SMTP だけで、HTTPS は通る
- 送り主を開発者の Gmail のままにでき、カードも独自ドメインも要らない。外部のサービスを増やさない（Google アカウントの中で完結する）
- 個人の Gmail から Apps Script で送れるのは 1 日 100 件ほど。送るのは招待、パスワード再設定、コメントの知らせだけで、15〜20 人なら足りる

## ほかの案

| 案 | 採らなかった理由 |
| :-- | :-- |
| Gmail API（OAuth のアプリを作る） | Google Cloud での設定が多い。アプリを「本番」にしないと 7 日で使えなくなる |
| メール配信サービス（Brevo など）の API | Gmail のアドレスを送り主にすると届きにくい。友人のアドレスを外部のサービスに渡すことになる。Resend は独自ドメインが要る |
| メールをやめ、招待のリンクを手で送る | パスワード再設定も毎回手作業になり、コメントの知らせもなくなる |
| SMTP が通る別のサービスへ移す | 無料でカードなしの候補がなく、移す手間が大きい |
