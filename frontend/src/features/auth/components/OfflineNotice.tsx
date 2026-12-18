import { AuthLayout } from '../../../components/AuthLayout/AuthLayout'
import { Button } from '../../../components/Button/Button'

/** 起動したときにサーバーへつながらなかったときの画面（オフライン、またはサーバーの障害）。 */
export function OfflineNotice({ onRetry }: { onRetry: () => void }) {
  const offline = typeof navigator !== 'undefined' && navigator.onLine === false
  return (
    <AuthLayout
      title={offline ? 'インターネットにつながっていません' : 'サーバーにつながりませんでした'}
    >
      <p>
        {offline
          ? 'Studia のページはサーバーから読み込むので、オフラインでは開けません。つながったら自動で読み込み直します。'
          : 'サーバーの起動に時間がかかっているか、一時的に止まっています。少し待ってから、もう一度試してください。'}
      </p>
      <div>
        <Button variant="secondary" onClick={onRetry}>
          もう一度試す
        </Button>
      </div>
    </AuthLayout>
  )
}
