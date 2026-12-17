import { Button } from '../../../components/Button/Button'
import { useCurrentUser, useLogout } from '../../auth/hooks'

export function HomePage() {
  const user = useCurrentUser()
  const logout = useLogout()
  return (
    <main>
      <h1>tangen</h1>
      <p>{user.display_name} さん</p>
      <Button variant="text" onClick={() => void logout()}>
        ログアウト
      </Button>
    </main>
  )
}
