import { PageTitle } from '../../../components/PageTitle/PageTitle'
import { useCurrentUser } from '../../auth/hooks'

export function HomePage() {
  const user = useCurrentUser()
  return <PageTitle>{user.display_name} さん</PageTitle>
}
