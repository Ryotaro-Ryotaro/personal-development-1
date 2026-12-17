import { Link } from 'react-router'

import { PageLayout } from '../../../components/PageLayout/PageLayout'
import { useCurrentUser } from '../../auth/hooks'

export function HomePage() {
  const user = useCurrentUser()
  return (
    <PageLayout>
      <h1>tangen</h1>
      <p>{user.display_name} さん</p>
      <Link to="/settings">設定</Link>
    </PageLayout>
  )
}
