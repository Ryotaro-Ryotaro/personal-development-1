import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useMemo, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router'

import { ApiError } from '../../../api/client'
import type { EditorTopic } from '../../../api/types'
import { Button } from '../../../components/Button/Button'
import { FormMessage } from '../../../components/FormMessage/FormMessage'
import { LoadState } from '../../../components/LoadState/LoadState'
import { PageTitle } from '../../../components/PageTitle/PageTitle'
import { Tabs } from '../../../components/Tabs/Tabs'
import { TextArea } from '../../../components/TextArea/TextArea'
import { TextField } from '../../../components/TextField/TextField'
import { useSubjects } from '../../home/api'
import { createTopic, deleteTopic, updateTopic, useEditorTopic } from '../api'
import { ImagesEditor } from '../components/ImagesEditor'
import { QuestionsEditor } from '../components/QuestionsEditor'
import { TopicPreview } from '../components/TopicPreview'
import { checkDraft, draftFromTopic, emptyDraft, toPayload, type TopicDraft } from '../draft'
import styles from './EditorPage.module.css'

type InputTab = 'body' | 'questions' | 'images'
type MobileView = 'input' | 'preview'

function EditorForm({ topic }: { topic?: EditorTopic }) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const subjects = useSubjects({ year: '', field: '' })
  const initial = useMemo(() => (topic ? draftFromTopic(topic) : emptyDraft), [topic])
  const [draft, setDraft] = useState<TopicDraft>(initial)
  const [saved, setSaved] = useState<TopicDraft>(initial)
  const [tab, setTab] = useState<InputTab>('body')
  const [mobileView, setMobileView] = useState<MobileView>('input')
  const location = useLocation()
  const notice = (location.state as { notice?: string } | null)?.notice
  const [message, setMessage] = useState<{ kind: 'error' | 'info'; text: string } | null>(
    notice ? { kind: 'info', text: notice } : null,
  )
  const [saving, setSaving] = useState(false)

  const problems = useMemo(() => checkDraft(draft), [draft])
  const canSave = problems.math.length === 0 && problems.fields.length === 0 && !saving
  const dirty = JSON.stringify(toPayload(draft)) !== JSON.stringify(toPayload(saved))

  // 保存していない変更があるまま閉じようとしたら、ブラウザに確認させる
  useEffect(() => {
    if (!dirty) return
    const warn = (event: BeforeUnloadEvent) => event.preventDefault()
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [dirty])

  const set = <K extends keyof TopicDraft>(key: K, value: TopicDraft[K]) =>
    setDraft((current) => ({ ...current, [key]: value }))

  const save = async () => {
    if (!canSave) return
    setSaving(true)
    setMessage(null)
    try {
      const payload = toPayload(draft)
      const result = topic ? await updateTopic(topic.id, payload) : await createTopic(payload)
      queryClient.setQueryData(['editor-topic', String(result.id)], result)
      await queryClient.invalidateQueries({ queryKey: ['editor-topics'] })
      await queryClient.invalidateQueries({ queryKey: ['topic', String(result.id)] })
      await queryClient.invalidateQueries({ queryKey: ['unit'] })
      setSaved(draft)
      const text = draft.status === 'published' ? '公開しました。' : '下書きを保存しました。'
      if (topic) {
        setMessage({ kind: 'info', text })
      } else {
        // 新しいテーマは、保存したら編集の URL に移る（図はここから付けられる）
        navigate(`/editor/topics/${result.id}`, { replace: true, state: { notice: text } })
      }
    } catch (e) {
      const text =
        e instanceof ApiError
          ? Object.entries(e.fieldErrors())
              .map(([key, value]) => `${key}: ${value}`)
              .join(' / ') || e.message
          : '通信に失敗しました。'
      setMessage({ kind: 'error', text })
    } finally {
      setSaving(false)
    }
  }

  const remove = async () => {
    if (!topic || !window.confirm(`「${topic.title}」を削除します。元に戻せません。`)) return
    await deleteTopic(topic.id)
    await queryClient.invalidateQueries({ queryKey: ['editor-topics'] })
    navigate('/editor', { replace: true })
  }

  return (
    <div className={styles.page}>
      <div className={styles.top}>
        <PageTitle>{topic ? 'テーマの編集' : '新しいテーマ'}</PageTitle>
        {topic && (
          <Link to={`/topics/${topic.id}`} className={styles.viewLink}>
            ページを見る
          </Link>
        )}
      </div>

      <div className={styles.meta}>
        <div className={styles.unitField}>
          <label htmlFor="editor-unit" className={styles.label}>
            単元
          </label>
          <select
            id="editor-unit"
            className={styles.select}
            value={draft.unit}
            onChange={(e) => set('unit', e.target.value)}
          >
            <option value="">選んでください</option>
            {(subjects.data ?? []).map((subject) => (
              <optgroup key={subject.id} label={subject.name}>
                {subject.units.map((unit) => (
                  <option key={unit.id} value={unit.id}>
                    {subject.name} › {unit.title}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
        </div>
        <TextField
          label="並び順"
          type="number"
          min={0}
          inputMode="numeric"
          value={draft.order}
          onChange={(e) => set('order', e.target.value)}
        />
      </div>
      <TextField
        label="タイトル"
        maxLength={100}
        value={draft.title}
        onChange={(e) => set('title', e.target.value)}
      />

      <Tabs
        label="表示"
        className={styles.mobileTabs}
        tabs={[
          { value: 'input', label: '入力' },
          { value: 'preview', label: 'プレビュー' },
        ]}
        value={mobileView}
        onChange={setMobileView}
      />

      <div className={styles.columns} data-view={mobileView}>
        <div className={styles.input}>
          <Tabs
            label="入力"
            tabs={[
              { value: 'body', label: '本文' },
              { value: 'questions', label: `確認問題（${draft.questions.length}）` },
              { value: 'images', label: `図（${topic?.images.length ?? 0}）` },
            ]}
            value={tab}
            onChange={setTab}
          />
          {tab === 'body' && (
            <TextArea
              label="本文（Markdown と数式）"
              hint="書き方は docs/content-guide.md。見出しは ## と ###、数式は $...$ と $$...$$、図は ![説明](image:番号)"
              code
              rows={24}
              value={draft.body}
              onChange={(e) => set('body', e.target.value)}
            />
          )}
          {tab === 'questions' && (
            <QuestionsEditor questions={draft.questions} onChange={(q) => set('questions', q)} />
          )}
          {/* 図は編集中の内容とは別に、すぐサーバーに保存される */}
          <div hidden={tab !== 'images'}>
            <ImagesEditor topicId={topic?.id} initial={topic?.images ?? []} />
          </div>
        </div>
        <div className={styles.preview}>
          <TopicPreview draft={draft} />
        </div>
      </div>

      <div className={styles.footer}>
        {problems.math.length > 0 && (
          <div role="alert" className={styles.problems}>
            <p className={styles.problemTitle}>
              数式のエラーが {problems.math.length} 件あります。直すまで保存できません。
            </p>
            <ul>
              {problems.math.map((error, i) => (
                <li key={i}>
                  {error.where} の {error.line} 行目 <code>{error.expression}</code>:{' '}
                  {error.message}
                </li>
              ))}
            </ul>
          </div>
        )}
        {problems.fields.length > 0 && (
          <ul className={styles.problems} aria-label="入力の漏れ">
            {problems.fields.map((text) => (
              <li key={text}>{text}</li>
            ))}
          </ul>
        )}
        {message && <FormMessage kind={message.kind}>{message.text}</FormMessage>}
        <div className={styles.actions}>
          <fieldset className={styles.status}>
            <legend className={styles.label}>状態</legend>
            <label>
              <input
                type="radio"
                name="status"
                checked={draft.status === 'draft'}
                onChange={() => set('status', 'draft')}
              />
              下書き
            </label>
            <label>
              <input
                type="radio"
                name="status"
                checked={draft.status === 'published'}
                onChange={() => set('status', 'published')}
              />
              公開
            </label>
          </fieldset>
          <Button onClick={() => void save()} disabled={!canSave}>
            {saving ? '保存中…' : '保存'}
          </Button>
          {dirty && <span className={styles.dirty}>保存していない変更があります</span>}
          {topic && (
            <Button variant="text" className={styles.delete} onClick={() => void remove()}>
              このテーマを削除
            </Button>
          )}
        </div>
      </div>
    </div>
  )
}

/** /editor/topics/new と /editor/topics/:id。左に入力、右にプレビュー。 */
export function EditorPage() {
  const { id } = useParams()
  const { data: topic, error } = useEditorTopic(id)
  if (!id) return <EditorForm />
  if (!topic) return <LoadState error={error} />
  return <EditorForm key={topic.id} topic={topic} />
}
