import styles from './ToggleGroup.module.css'

type Option<T> = { value: T; label: string }

type Props<T> = {
  label: string
  options: Option<T>[]
  value: T
  onChange: (value: T) => void
}

/** 1 つだけ選べるボタンの並び（絞り込みや並び替え）。選んでいるものは黒い地に白い文字。 */
export function ToggleGroup<T extends string>({ label, options, value, onChange }: Props<T>) {
  return (
    <div className={styles.group} role="group" aria-label={label}>
      <span className={styles.label} aria-hidden="true">
        {label}
      </span>
      <div className={styles.options}>
        {options.map((option) => (
          <button
            key={option.value}
            type="button"
            className={styles.option}
            aria-pressed={option.value === value}
            onClick={() => onChange(option.value)}
          >
            {option.label}
          </button>
        ))}
      </div>
    </div>
  )
}
