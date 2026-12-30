import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router'
import { api, load } from '../api/client.ts'
import { Button } from '../components/Button.tsx'

export function SignOut() {
  const client = useQueryClient()
  const navigate = useNavigate()
  const signOut = useMutation({
    // The backend redirects to the start page, which isn't JSON.
    mutationFn: () =>
      load(api.POST('/api/v1/auth/logout', { parseAs: 'text' })),
    onSuccess: () => {
      void navigate('/login', { replace: true })
      // Going back loads everything again, which needs a new sign-in.
      client.clear()
    },
  })

  return (
    <>
      <Button
        look="quiet"
        busy={signOut.isPending}
        onClick={() => signOut.mutate()}
      >
        Sign out
      </Button>
      {signOut.error && <p role="alert">{signOut.error.message}</p>}
    </>
  )
}
