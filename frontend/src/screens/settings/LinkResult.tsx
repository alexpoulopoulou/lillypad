import { useSearchParams } from 'react-router'
import { Notice } from '../../components/Notice.tsx'

const errors = new Map([
  ['expired', 'Linking the bank took too long. Please start again.'],
  ['refused', 'The bank didn’t give access. Please start again.'],
  [
    'no_account',
    'The bank shared no account in euros. Check at Enable Banking that your accounts are linked to the application.',
  ],
  ['unavailable', 'The bank can’t be reached. Please try again later.'],
])

/** Says how it went when the user comes back from the bank. */
export function LinkResult() {
  const [params] = useSearchParams()
  // Anybody can write a link with another code, so its text is never shown.
  const error = errors.get(params.get('error') ?? '')

  if (error) return <Notice kind="error">{error}</Notice>
  if (params.get('linked') !== 'true') return null
  return <Notice>The bank is linked. Sync now to get its transactions.</Notice>
}
