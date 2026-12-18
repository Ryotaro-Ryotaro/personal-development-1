import { Link } from 'react-router'

import { useCurrentUser } from '../../features/auth/hooks'
import { Icon } from '../Icon/Icon'
import type { IconName } from '../Icon/icons'
import styles from './Header.module.css'

function IconLink({ to, label, icon }: { to: string; label: string; icon: IconName }) {
  return (
    <Link to={to} className={styles.iconLink} aria-label={label} title={label}>
      <Icon name={icon} />
    </Link>
  )
}

export function Header({ wide = false }: { wide?: boolean }) {
  const user = useCurrentUser()
  return (
    <header className={styles.header}>
      <div className={wide ? `${styles.inner} ${styles.wide}` : styles.inner}>
        <Link to="/" className={styles.brand}>
          Studia
        </Link>
        <nav className={styles.nav} aria-label="メニュー">
          <IconLink to="/stars" label="スター" icon="star" />
          {user.is_staff && <IconLink to="/editor" label="編集" icon="edit_note" />}
          <IconLink to="/settings" label="設定" icon="settings" />
        </nav>
      </div>
    </header>
  )
}
