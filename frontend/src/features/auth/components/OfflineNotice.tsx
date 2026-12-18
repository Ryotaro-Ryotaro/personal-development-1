import { AuthLayout } from '../../../components/AuthLayout/AuthLayout'
import { Button } from '../../../components/Button/Button'

/** 起動したときにサーバーへつながらなかった（オフラインなど）ときの画面。 */
export function OfflineNotice({ onRetry }: { onRetry: () => void }) {
  return (
    <AuthLayout title="インターネットにつながっていません">
      <p>
        Studia
        のページはサーバーから読み込むので、オフラインでは開けません。つながったら自動で読み込み直します。
      </p>
      <div>
        <Button variant="secondary" onClick={onRetry}>
          もう一度試す
        </Button>
      </div>
    </AuthLayout>
  )
}
