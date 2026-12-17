import { PageLayout } from '../../../components/PageLayout/PageLayout'
import { Button } from '../../../components/Button/Button'
import { useCurrentUser, useLogout } from '../../auth/hooks'
import { ChangePasswordForm } from '../components/ChangePasswordForm'
import { DeleteAccountForm } from '../components/DeleteAccountForm'
import { DisplayNameForm } from '../components/DisplayNameForm'
import styles from './SettingsPage.module.css'

export function SettingsPage() {
  const user = useCurrentUser()
  const logout = useLogout()
  return (
    <PageLayout>
      <h1 className={styles.title}>設定</h1>
      <section className={styles.section} aria-labelledby="settings-profile">
        <h2 id="settings-profile" className={styles.heading}>
          プロフィール
        </h2>
        <p className={styles.note}>メールアドレス: {user.email}</p>
        <DisplayNameForm />
      </section>
      <section className={styles.section} aria-labelledby="settings-password">
        <h2 id="settings-password" className={styles.heading}>
          パスワード
        </h2>
        <ChangePasswordForm />
      </section>
      <section className={styles.section} aria-labelledby="settings-logout">
        <h2 id="settings-logout" className={styles.heading}>
          ログアウト
        </h2>
        <div>
          <Button variant="secondary" onClick={() => void logout()}>
            ログアウト
          </Button>
        </div>
      </section>
      <section className={styles.section} aria-labelledby="settings-delete">
        <h2 id="settings-delete" className={styles.heading}>
          アカウントの削除
        </h2>
        <DeleteAccountForm />
      </section>
    </PageLayout>
  )
}
