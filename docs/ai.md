# レジュモン Claude API 連携の設計

最終更新: 2026-12-13。問題の自動作成・類題の作成・使用量の記録・予算の上限まわりを、実装できる粒度でまとめる。方針は `CLAUDE.md` の「Claude API の使い方」が正。モデル名・料金・制限は 2026 年 12 月時点の公式情報で確認した。**SDK の関数名や引数は、実装する前に必ず公式ドキュメントで確かめる**（このファイルのコードは形を示すための例）。

## 1. 全体の流れ

```
[ブラウザ] PDF をアップロード ─┐
[ブラウザ] 類題を依頼 ─────────┤
[ブラウザ] 資料から作り直す ───┤
                               ▼
        [Django API] 検査 → 予算チェック → GenerationRequest（pending）を保存
                               │          （予算の上限なら PDF だけ保存して依頼は作らない）
   ┌───────────────────────────┘   4 時間おき（GitHub Actions の cron）
   ▼
[manage.py run_generation]
   ① 結果の取り込み: submitted の Batch が終わっていれば結果を読み、
      使用量を記録 → 検証 → 問題・単元の案を保存 → 通知（succeeded / failed）
   ② 送信: pending を集め、予算を再チェックして Batch を 1 つ作る（submitted）
   ③ まとめた通知メールを送る
```

資料のアップロード 1 回で、依頼を 2 件作る: 問題の作成（kind=from_material、Opus）と単元の案（kind=unit_proposal、Sonnet）。2 件は同じ Batch に入れて送る。

- ①を②より先に行う。取り込みで使用額が確定してから、次の送信の予算を判断するため
- Batch API の結果はたいてい 1 時間以内、最長 24 時間で返る。定期ジョブが 4 時間おきなので、依頼から完成までは通常 4〜8 時間、最長で約 1 日半
- 定期ジョブが同時に 2 つ動かないように、GitHub Actions の `concurrency` を設定する

## 2. 作成依頼（GenerationRequest）の状態

| 状態 | 意味 | 次の状態 |
| :---- | :---- | :---- |
| pending | 作成待ち。まだ送っていない | submitted（送信）、canceled（依頼者か管理者が取り消し。資料やアカウントの削除でも取り消し） |
| submitted | Batch に送った。batch_id と custom_id を持つ | succeeded、failed、pending（再試行） |
| succeeded | 問題を保存した | ― |
| failed | 失敗した。error_message に理由 | pending（管理者が再実行。retry_count + 1） |
| canceled | 取り消した | ― |

**取り消し**

- 利用者が取り消せるのは pending だけ（`POST /generation-requests/{id}/cancel/`）。Batch API は Batch 全体の取り消しはできるが、中の 1 件だけを取り消すことはできないため、submitted は取り消せない
- 資料からの作成を取り消すと、同じ資料の単元の案の依頼も（pending なら）取り消す
- 資料やアカウントを削除したときは、submitted の依頼も canceled にする。結果があとで届いたら、**使用量だけ記録して問題は保存しない**（料金はかかっているため）

**Batch の結果ごとの扱い**

| 結果 | 扱い |
| :---- | :---- |
| succeeded で `stop_reason` が `end_turn` | JSON を検証して保存 → succeeded。検証に失敗したら failed |
| succeeded で `stop_reason` が `max_tokens` | 出力が途中で切れている → failed（max_tokens の見直しが必要） |
| succeeded で `stop_reason` が `refusal` | 安全のため断られた → failed。Batch ではサーバー側の自動フォールバックが使えないので、管理者が内容を確認する |
| errored（`invalid_request_error`） | リクエストの作りが悪い → failed |
| errored（それ以外） | サーバー側の一時的な問題 → retry_count < 2 なら pending に戻す。超えたら failed |
| expired | 24 時間以内に処理されなかった → retry_count < 2 なら pending に戻す |
| canceled | Batch ごと取り消した → canceled |

**どの結果でも、`usage` があれば必ず先に使用量を記録する。** 検証に失敗しても、トークンの料金はかかっているため。

**二重取り込みを防ぐ:** 取り込みは依頼 1 件ごとにトランザクションにし、状態が submitted のものだけを処理する。custom_id は `genreq-{id}-{retry_count}`（英数字・`-`・`_` で 64 文字以内）にし、結果は並び順ではなく custom_id で依頼と対応させる（Batch の結果の順番は保証されない）。

## 3. 何をどのモデルで作るか

### 3-1. 機能とモデル

| 機能 | モデル | 入力 | 出力 | 送り方 |
| :---- | :---- | :---- | :---- | :---- |
| 資料からの問題作成 | `claude-opus-5-5` | PDF、授業名、承認済みの単元、問題数（1〜10）と難易度配分 | 問題の配列 | Batch |
| 単元の案 | `claude-sonnet-5-5` | PDF、授業名、既存の単元（承認済み・提案中） | 足りない単元の名前と説明 | Batch（問題の作成と同じ Batch） |
| 類題の作成 | `claude-sonnet-5-5` | 元の問題（問題文・解答・解説・単元・キーワード・難易度）、作る問題数（1〜5、デフォルト 3） | 問題の配列 | Batch |
| 勉強計画エージェント（第 2 段階） | `claude-sonnet-5-5` | 会話、ツールの結果 | 会話、計画 | 通常の Messages API（ストリーミング） |

モデル名はコードに直接書かず、設定（環境変数）から読む（5 章）。

### 3-2. 単元の案を Sonnet の別の依頼にする（2026-12-12 決定）

CLAUDE.md のとおり、単元の案は `claude-sonnet-5-5` で、問題の作成とは別の依頼として作る（`docs/decisions/0004-unit-proposals-sonnet.md`）。

- 単元の案と問題の作成は **同じ Batch に並べて送る**。順番に処理すると（単元の案 → 問題の作成）、定期ジョブ 1 回分（4 時間）余計に待つため
- そのため、問題の作成（Opus）は同じ資料から出た単元の案を見られない。Opus には **承認済み** の単元だけを渡し、合うものがなければ未分類（`unit_name` が null）にさせる
- 単元の案は 1 つの資料につき 1 回だけ作る。資料のページから問題を作り直すときは、その資料の unit_proposal が succeeded なら作らない
- 費用: PDF をもう一度送るので、30 ページの資料で 1 回あたり約 15 円増える（6-3）。5 週目の実測で高すぎれば、pypdf で取り出した文字だけを送る（手書きノートなど文字が取れない資料だけ PDF を送る）方法を検討する
- 未分類の問題は、管理者が単元を承認したあとに管理画面で振り分ける（requirements.md の 3-3）。振り分けが大変になったら、承認済みの単元と問題文を Sonnet に渡して振り分けの案を出させる機能を後で足す（第 1 段階では作らない）

## 4. リクエストの作り方

### 4-1. 共通

- Python の公式 SDK `anthropic` を使う。クライアントは `generation/ai/client.py` の 1 か所で作り、テストではここを差し替える
- Batch は `client.messages.batches.create(requests=[...])` で作り、`client.messages.batches.retrieve(id).processing_status == "ended"` で終わったか確かめ、`client.messages.batches.results(id)` で結果を読む
- 出力は **構造化出力**（`output_config={"format": {"type": "json_schema", "schema": ...}}`）で JSON に固定し、保存前に Pydantic のモデルで検証する。古い `output_format` 引数は使わない
- `claude-opus-5-5` と `claude-sonnet-5-5` では、`tool_choice` でツールを強制すると 400 エラーになる。JSON がほしいときは構造化出力を使う
- 思考（thinking）は Opus 5.5 では止められない。深さは `output_config` の `effort` で決める。Opus 5.5 の既定は `medium` なので、明示して書く。思考のトークンも出力トークンとして課金される
- `max_tokens` は、問題作成 32,000、類題 16,000 から始める（Batch はストリーミングしないが、時間切れの心配はない）。`stop_reason == "max_tokens"` が出たら増やす
- 1 回の Batch は最大 10 万件・256MB。PDF を base64 で入れると 1 件あたり最大約 27MB になるので、**合計が 200MB を超えないように Batch を分ける**
- 1 リクエストの上限は 32MB・600 ページ。アップロードの上限（20MB・100 ページ、designs.md の #14）はこれより小さくしてある

### 4-2. 資料からの問題作成

```python
# 形を示すための例。実装時に公式ドキュメントで確認すること
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

Request(
    custom_id=f"genreq-{req.id}-{req.retry_count}",
    params=MessageCreateParamsNonStreaming(
        model=settings.CLAUDE_MODEL_GENERATION,      # claude-opus-5-5
        max_tokens=32000,
        output_config={
            "effort": settings.CLAUDE_EFFORT_GENERATION,  # まず "medium"
            "format": {"type": "json_schema", "schema": PROBLEM_SET_SCHEMA},
        },
        system=SYSTEM_PROMPT_GENERATION,             # 毎回同じ文面（4-4）
        messages=[{
            "role": "user",
            "content": [
                {"type": "document", "source": {
                    "type": "base64", "media_type": "application/pdf", "data": pdf_b64,
                }},
                {"type": "text", "text": build_user_text(req)},  # 授業名、単元一覧、問題数
            ],
        }],
    ),
)
```

- PDF のブロックは、テキストのブロックより **前** に置く
- `build_user_text` に入れるもの: 授業名、**承認済み** の単元（名前の一覧。なければ「なし」）、難易度ごとの問題数（合計 1〜10）、資料の種類（講義資料・手書きノート）
- 問題数の上限 10 問は、`max_tokens` 32,000 に収まる量（1 問あたり出力 約 2,500 トークン + 思考）から決めた。上限を変えるときは `max_tokens` も見直す

### 4-3. 出力の JSON スキーマ

```json
{
  "type": "object",
  "properties": {
    "problems": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "difficulty": {"type": "string", "enum": ["basic", "standard", "advanced"]},
          "unit_name": {"type": "string"},
          "keywords": {"type": "array", "items": {"type": "string"}},
          "question": {"type": "string"},
          "answer": {"type": "string"},
          "explanation": {"type": "string"},
          "source_pages": {"type": "array", "items": {"type": "integer"}}
        },
        "required": ["difficulty", "unit_name", "keywords", "question", "answer", "explanation", "source_pages"],
        "additionalProperties": false
      }
    }
  },
  "required": ["problems"],
  "additionalProperties": false
}
```

`unit_name` は渡した承認済みの単元名のどれか。合うものがなければ空文字（`""`）にさせ、未分類として保存する。類題も同じ形にする（`source_pages` は元の問題と同じでよい）。スキーマで書けない約束（問題数、キーワードは 2〜5 個、ページ番号が資料の範囲内）は、Pydantic の検証で確かめる。問題数が足りないときは、作れた分だけ保存して依頼者に知らせる（全部を捨てない）。

**保存するとき**

- `unit_name` が承認済みの単元と一致すればそれにひも付ける。空文字や一覧にない名前なら未分類（`unit=None`）にする。**ここでは Unit を作らない**（単元の案は 4-5 の依頼で作る）。比較の前に前後の空白を取り、全角英数を半角にする
- 依頼が canceled になっていたら（資料やアカウントの削除）、使用量だけ記録して問題は保存しない
- キーワードは正規化してから Keyword を探し、なければ作る
- 問題の作成者は依頼者、`is_ai_generated=True`

### 4-4. 指示文（システムプロンプト）に入れること

開発者の既存スキル problems-create と university-lecture-materials の考え方を、API 向けに短くまとめて使う。指示文は `generation/ai/prompts.py` に置き、毎回同じ文面にする（日時などの変わる値は入れない）。

- 役割: 日本の大学初年度向けの問題作成者。出力はすべて日本語
- **使ってよい解法は資料の中で導入されているものだけ**。資料にない解法を問題でも解答でも使わない
- 記号・用語・単位・符号の決め方（虚数単位 $j$／$i$、電流の向きなど）は資料にそろえる
- 難易度の目安
  - 基礎: 定義や公式をそのまま当てはめれば解ける
  - 標準: 授業の例題と同じくらい。2〜3 段階の手順で解ける
  - 応用: 複数の考え方を組み合わせる。試験の最後の問題くらい
- 資料に問題が載っていれば、同じ手順で解ける類題（数値や設定を変える）を優先して作る
- 答えがきれいな数（整数、簡単な分数、扱いやすい根号）になるように数値を選び、作ったあと自分で検算する
- 解説は次の順に書く: ①同じ型の問題へのアプローチ（着眼点、使う定理、手順）②途中式を省略しない解答 ③よくある間違い（あれば）
- 書式: Markdown。数式は LaTeX で、文中は `$...$`、別の行は `$$...$$`。HTML は書かない
- 単元: 渡された承認済みの単元の一覧から選ぶ。合うものがなければ空文字にする（新しい単元名を作らない）
- キーワード: 検索に使う 2〜5 個。資料で使われている用語にする
- `source_pages`: 問題の元になったページ（1 始まり）

指示文はまず手元のスクリプト（`backend/scripts/try_prompt.py` など。本番のコードとは別）で 2〜3 種類の資料に試し、質と費用を確かめてから組み込む（ロードマップの 5 週目）。

### 4-5. 単元の案（Sonnet）

問題の作成と同じ Batch に、別のリクエストとして入れる。PDF のブロックを先に置くのは 4-2 と同じ。

- モデル: `settings.CLAUDE_MODEL_LIGHT`（`claude-sonnet-5-5`）。`effort` は `settings.CLAUDE_EFFORT_UNITS`（まず `low`）。`max_tokens` は 4,000 から始める
- `build_user_text` に入れるもの: 授業名、既存の単元（承認済みと提案中の名前の一覧）、資料の種類
- 指示文（`prompts.py` の `SYSTEM_PROMPT_UNITS`）に入れること: 単元は「共通の考え方・解法でまとまる範囲」にし、細かく分けすぎない（1 回の授業で 1〜3 個が目安）。既存の単元で足りる内容は出さない。名前は資料の見出しや用語に合わせた短い日本語にする。説明は 1 文

**出力の JSON スキーマ**

```json
{
  "type": "object",
  "properties": {
    "new_units": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "name": {"type": "string"},
          "description": {"type": "string"}
        },
        "required": ["name", "description"],
        "additionalProperties": false
      }
    }
  },
  "required": ["new_units"],
  "additionalProperties": false
}
```

**保存するとき:** 名前を正規化し、同じ授業の既存の単元（承認済み・提案中）と一致するものは捨てる。残りを Unit（status=proposed, proposed_from=資料）として保存する。使用量は機能 `propose_units` で、資料の投稿者に記録する。単元の案が失敗しても、問題の作成には影響させない（管理者にだけ通知する）。

### 4-6. 使わないもの（第 1 段階）

- **プロンプトキャッシュ**: 指示文が短く、PDF は毎回違うので効果がほぼない。費用を測ってから考える
- **コード実行ツールでの検算**: 正確さは上がるが、費用と仕組みが増える。誤り報告の件数を見てから考える
- **Files API**: PDF を Anthropic 側に保存せずに済むよう、base64 で送る。Batch のサイズが問題になったら検討する（Batch のリクエストで file_id が使えるかは、そのときに公式ドキュメントで確認する）

## 5. 設定（環境変数）

`.env.example` に次を書く。単価と為替は変わるので、コードに直接書かない。

| 変数 | 例 | 意味 |
| :---- | :---- | :---- |
| `ANTHROPIC_API_KEY` | （空） | API キー。**絶対にコミットしない** |
| `CLAUDE_MODEL_GENERATION` | `claude-opus-5-5` | 資料からの問題作成 |
| `AI_BACKEND` | `fake` | `fake`（偽物のクライアント。開発中とテスト）か `anthropic`（本物の API。本番だけ）。9 章 |
| `CLAUDE_MODEL_LIGHT` | `claude-sonnet-5-5` | 単元の案、類題、勉強計画エージェント |
| `CLAUDE_EFFORT_GENERATION` | `medium` | 問題作成の effort |
| `CLAUDE_EFFORT_UNITS` | `low` | 単元の案の effort |
| `AI_MAX_PROBLEMS_PER_REQUEST` | `10` | 資料からの作成 1 回の問題数の上限 |
| `AI_MAX_SIMILAR_PER_REQUEST` | `5` | 類題 1 回の問題数の上限 |
| `CLAUDE_PRICES_JSON` | 下の表を JSON にしたもの | モデルごとの単価（USD / 100 万トークン） |
| `USD_JPY_RATE` | `155` | 円換算の為替レート。月に 1 回くらい見直す |
| `AI_MONTHLY_BUDGET_JPY` | `4000` | 全体の月の上限 |
| `AI_BUDGET_STOP_RATIO` | `0.9` | この割合を超えたら新しい依頼を受け付けない |
| `AI_USER_MONTHLY_GUIDE_JPY` | `500` | 勉強計画エージェントの 1 人あたりの目安（第 2 段階） |
| `AI_GENERATION_ENABLED` | `true` | `false` で定期ジョブが送信しない（緊急停止用） |

**単価（2026 年 12 月時点、USD / 100 万トークン、通常の API）**

| モデル | 入力 | 出力 | キャッシュ読み込み | キャッシュ書き込み（5 分） |
| :---- | :---- | :---- | :---- | :---- |
| claude-opus-5-5 | 4.00 | 20.00 | 0.20 | 入力の 1.25 倍 |
| claude-sonnet-5-5 | 2.00 | 10.00 | 0.10 | 入力の 1.25 倍 |

Batch API は、すべてのトークンが上の **半額**。

## 6. 使用量の記録と予算

### 6-1. 記録

API の結果を受け取ったら、毎回次を行う（Batch も通常の呼び出しも同じ関数を通す）。

1. `usage` から `input_tokens`、`output_tokens`、`cache_creation_input_tokens`、`cache_read_input_tokens` を読む
2. 費用を計算する

   ```
   cost_usd = ( input_tokens × 入力単価
              + output_tokens × 出力単価
              + cache_creation_input_tokens × 入力単価 × 1.25
              + cache_read_input_tokens × キャッシュ読み込み単価 ) ÷ 1,000,000
   Batch なら cost_usd × 0.5
   cost_jpy = cost_usd × USD_JPY_RATE（小数点以下 2 桁で保存）
   ```

3. ApiUsage を 1 行追加し、同じトランザクションで MonthlyUsage（ユーザー・月・機能）に加算する。月は日本時間で区切る
4. 計算に使った為替レートも ApiUsage に保存する（あとでレートを変えても過去の金額は変えない）

金額は「概算」と表示する。実際の請求は Anthropic Console で確認する。

**書き換えられないようにする:** ApiUsage と MonthlyUsage には書き込みの API を作らない。Django 管理画面では `has_add_permission`・`has_change_permission`・`has_delete_permission` を False にして閲覧だけにする。テストで、API から書き換えようとすると 403 か 405 になることを確かめる。

### 6-2. 予算の上限

依頼を受け付けるとき（API）と、Batch に送るとき（定期ジョブ）の 2 回確かめる。

```
今月の使用額 = その月の MonthlyUsage.cost_jpy の合計（全員・全機能）
予約額       = pending と submitted の依頼の見積もりの合計
受け付ける条件: 今月の使用額 + 予約額 + 今回の見積もり ≤ AI_MONTHLY_BUDGET_JPY × AI_BUDGET_STOP_RATIO
```

- 見積もり: 資料からの作成は「ページ数 × 3,000 トークン」を入力、「問題数 × 2,500 トークン」を出力とする。単元の案は入力「ページ数 × 3,000」・出力 2,000（Sonnet）。類題は入力 3,000・出力「問題数 × 2,000」。資料のアップロードでは、問題の作成と単元の案の合計で判断する。係数は設定にし、5 週目の実測で直す
- アップロードで受け付けないときは、**PDF は保存し、作成依頼だけ作らない**。画面に「資料は保存しました。今月の AI の予算に達したため、問題の作成は来月以降に資料のページから依頼してください」と出す。類題や作り直しの依頼で受け付けないときは「今月の AI の予算に達したため、来月まで作成できません」と出す
- 定期ジョブでは、条件を満たさない依頼は pending のまま残し、管理者に 1 回だけ通知する
- 全体の使用額が予算の 8 割と 10 割に達したら、管理者に通知する
- 念のため、Anthropic Console でも月の利用上限（例: 30 ドル）を設定する。アプリの計算がずれても、ここで必ず止まる

### 6-3. 費用の目安

PDF は 1 ページあたりおおよそ 2,000〜3,500 トークン（文字の量と、ページの画像の分）。思考のトークンも出力に含まれる。

| 作業 | 入力 | 出力（思考を含む） | 費用（Batch、1 ドル 155 円） |
| :---- | :---- | :---- | :---- |
| 30 ページの資料から 6 問（Opus） | 約 6〜10 万 | 約 1〜1.5 万 | 約 30〜55 円 |
| 30 ページの資料の単元の案（Sonnet、effort low） | 約 6〜10 万 | 約 1,000〜3,000 | 約 10〜17 円 |
| 類題 3 問（Sonnet） | 約 3,000 | 約 5,000〜8,000 | 約 4〜7 円 |

資料のアップロード 1 回（6 問 + 単元の案）で約 40〜70 円。月 4,000 円なら、およそ 55〜100 回分。README の目安（約 30 円、約 3〜4 円）は少なめの見積もりなので、5 週目に実測して README と見積もりの係数を直す。

## 7. テスト

- **テストでは Claude API を実際に呼ばない。** テストの設定では `AI_BACKEND=fake` にし、細かい結果（失敗や `max_tokens` など）を試すときは `generation/ai/client.py` の関数を pytest の `monkeypatch` かフィクスチャで差し替える
- Batch の結果は、本物と同じ形の偽物（custom_id、result.type、message.content、usage、stop_reason）をテスト用のファクトリで作る
- 必ず書くテスト
  - 予算の上限: 上限を超える依頼が API で断られる／定期ジョブで送られない
  - 使用量: 費用の計算（Batch の半額を含む）、MonthlyUsage への加算、API と管理画面から書き換えられない
  - 取り込み: 成功で問題が保存される／単元の案で Unit（proposed）が保存され、既存と同じ名前は増えない／一覧にない単元名の問題は未分類になる／`max_tokens`・`refusal`・JSON の検証失敗で failed になり、使用量は記録される／同じ結果を 2 回取り込んでも問題が増えない／canceled の依頼の結果は使用量だけ記録され、問題は保存されない
  - 権限と取り消し: 他人の依頼が見えない、作成待ちの取り消しは依頼者と管理者だけ、submitted は取り消せない
  - 上限: 11 問以上の依頼、類題 6 問以上の依頼は断られる

## 8. 定期実行（GitHub Actions）

- `.github/workflows/generation.yml` で `cron: "0 */4 * * *"`（UTC の 0・4・8・12・16・20 時 = 日本時間の 9・13・17・21・1・5 時）に `uv run python manage.py run_generation` を動かす。手動でも動かせるように `workflow_dispatch` も付ける
- 本番の DB の接続先、`ANTHROPIC_API_KEY`、PDF の保存先とメール送信の鍵は、GitHub の Environment `production`（main からだけ使える）の Secrets に入れ、job に `environment: production` を書く。リポジトリ全体の Secrets には入れない（作業中のブランチから本番の鍵を使えないようにするため）
- リポジトリは public なので、ワークフローのログに鍵や利用者のデータ（メールアドレス、問題の本文など）を出さない。ログは誰でも読める
- `concurrency: { group: generation, cancel-in-progress: false }` で、前の実行が終わるまで次を始めない
- 実行時間: 1 回 1〜2 分 × 月 約 186 回。public リポジトリなので標準のランナーは無料で、上限もない（designs.md の #20）
- public リポジトリでは、60 日間コミットなどの動きがないと cron のワークフローが自動で止まる。止まると問題が作られなくなるので、長期休みの後は Actions の画面で確かめる
- GitHub Actions の cron は混んでいると数分〜数十分遅れることがある。4 時間おきなので問題にならない

## 9. 開発中の AI（偽物のクライアント）

2026-12-12 決定（`docs/decisions/0006-fake-ai-in-development.md`）。**開発中は本物の Claude API を呼ばない。**

- `AI_BACKEND` が `fake` のとき、`generation/ai/client.py` は本物の Anthropic クライアントの代わりに `generation/ai/fake.py` の偽物を返す。開発用の `.env` とテストは `fake`、本番だけ `anthropic` にする。`.env.example` の初期値も `fake`
- 偽物は本物と同じ形で動く: `batches.create` は偽の Batch ID を返し、`batches.retrieve` はすぐ `ended` を返し、`batches.results` は依頼の内容から作った結果を返す
  - 資料からの作成: 指定された難易度ごとの問題数だけ、数式入りの決まった問題（「【偽】基礎問題 1: $x^2 = 4$ を解け」など）を返す。単元は承認済みの先頭か空文字
  - 単元の案: 「【偽】単元 A」のような名前を 1〜2 個返す
  - 類題: 指定された数だけ、元の問題に「（類題）」を付けたものを返す
  - `usage` は決まったトークン数を返し、モデル名は `fake` にする。`CLAUDE_PRICES_JSON` の `fake` の単価を 0 にして、金額は 0 円で記録する
- 開発中は `uv run python manage.py run_generation` を手で 2 回実行すると、1 回目で送信、2 回目で取り込みが済み、問題ができる。GitHub Actions は待たない
- 偽物でも、状態の移り方・使用量の記録・通知・予算のチェックは本物と同じコードを通る。予算の上限の動きを画面で試したいときは、`AI_MONTHLY_BUDGET_JPY` を小さくし、偽物の単価を 0 以外にする
- 本物の API を使うのは、5 週目にプロンプトを試すスクリプト（`backend/scripts/try_prompt.py`。開発者が自分で実行するときだけ）と本番だけ
