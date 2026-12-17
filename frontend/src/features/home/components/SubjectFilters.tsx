import { ToggleGroup } from '../../../components/ToggleGroup/ToggleGroup'
import { useFields, type SubjectFilter } from '../api'
import styles from './SubjectFilters.module.css'

const YEARS = [
  { value: '', label: 'すべて' },
  { value: '1', label: '1' },
  { value: '2', label: '2' },
  { value: '3', label: '3' },
  { value: '4', label: '4' },
]

type Props = { value: SubjectFilter; onChange: (value: SubjectFilter) => void }

export function SubjectFilters({ value, onChange }: Props) {
  const fields = useFields()
  const fieldOptions = [
    { value: '', label: 'すべて' },
    ...(fields.data ?? []).map((f) => ({ value: String(f.id), label: f.name })),
  ]
  return (
    <div className={styles.filters}>
      <ToggleGroup
        label="回生"
        options={YEARS}
        value={value.year}
        onChange={(year) => onChange({ ...value, year })}
      />
      <ToggleGroup
        label="分野"
        options={fieldOptions}
        value={value.field}
        onChange={(field) => onChange({ ...value, field })}
      />
    </div>
  )
}
