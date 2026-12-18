import { useParams } from 'react-router'

import { AuthLayout } from '../../../components/AuthLayout/AuthLayout'
import { acceptInvitation } from '../api'
import { SetPasswordForm } from '../components/SetPasswordForm'

export function InvitePage() {
  const { uid = '', token = '' } = useParams()
  return (
    <AuthLayout title="パスワードの設定">
      <p>Studia へようこそ。ログインに使うパスワードを決めてください。</p>
      <SetPasswordForm
        submit={(password) => acceptInvitation(uid, token, password)}
        submitLabel="設定する"
        invalidLinkMessage="このリンクは無効か、有効期限（3 日）が切れています。管理者に招待メールをもう一度送ってもらってください。"
      />
    </AuthLayout>
  )
}
