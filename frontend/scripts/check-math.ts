/**
 * import_topics --dump の JSON を標準入力から読み、数式と書き方を確かめる（スキル /import-topics で使う）。
 * 数式は編集画面と同じ方法で確かめる。数式のエラーが 1 つでもあれば、終了コード 1。
 *
 * 使い方（backend/ で）:
 *   uv run python manage.py import_topics ファイル --dump | node ../frontend/scripts/check-math.ts
 */
import { checkDump, type Dump } from '../src/lib/importCheck.ts'

const chunks: Buffer[] = []
for await (const chunk of process.stdin) chunks.push(chunk as Buffer)
const input = Buffer.concat(chunks).toString('utf-8').trim()
if (!input) {
  console.error(
    'import_topics --dump の出力がありません（ファイルの形の誤りで止まった可能性があります）',
  )
  process.exit(2)
}

const dump = JSON.parse(input) as Dump
const { errors, notes } = checkDump(dump)

for (const warning of dump.warnings) console.log(`知らせ: ${warning}`)
for (const note of notes) console.log(`注意: ${note.line} 行目（${note.where}）: ${note.message}`)
if (errors.length === 0) {
  console.log(`数式のエラーはありません（テーマ ${dump.topics.length} 個）。`)
} else {
  console.log(`数式のエラーが ${errors.length} 個あります。`)
  for (const error of errors) {
    console.log(`${error.line} 行目（${error.where}）: ${error.message}`)
    console.log(`    ${error.expression}`)
  }
  process.exitCode = 1
}
