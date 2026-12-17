import { icons, type IconName } from './icons'
import styles from './Icon.module.css'

type Props = {
  name: IconName
  /** md は 24px（既定）、sm は 16px */
  size?: 'sm' | 'md'
  className?: string
}

/**
 * Material Symbols のアイコン。飾りなので読み上げない（意味はボタンの aria-label などで伝える）。
 * SVG はパッケージに入っている固定のファイルなので、そのまま埋め込んでも安全。
 */
export function Icon({ name, size = 'md', className }: Props) {
  return (
    <span
      className={[styles.icon, styles[size], className].filter(Boolean).join(' ')}
      aria-hidden="true"
      dangerouslySetInnerHTML={{ __html: icons[name] }}
    />
  )
}
