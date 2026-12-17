import { Link, useParams } from 'react-router'

import { AuthLayout } from '../../../components/AuthLayout/AuthLayout'
import { confirmPasswordReset } from '../api'
import { SetPasswordForm } from '../components/SetPasswordForm'

export function PasswordResetConfirmPage() {
  const { uid = '', token = '' } = useParams()
  return (
    <AuthLayout title="新しいパスワード">
      <SetPasswordForm
        submit={(password) => confirmPasswordReset(uid, token, password)}
        submitLabel="変更する"
        invalidLinkMessage={
          <>
            このリンクは無効か、有効期限（3 日）が切れています。
            <Link to="/password-reset">もう一度メールを送る</Link>
          </>
        }
      />
    </AuthLayout>
  )
}
