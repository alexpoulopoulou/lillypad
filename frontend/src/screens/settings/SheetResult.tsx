import { useSearchParams } from 'react-router'
import { Notice } from '../../components/Notice.tsx'

const errors = new Map([
  ['expired', 'Saving took too long. Please start again.'],
  ['refused', 'Lillypad needs your permission to save a file in Google Drive.'],
  [
    'disabled',
    'Google Drive isn’t turned on for Lillypad yet. Enable the Google Drive API in your Google Cloud project, and try again.',
  ],
  ['unavailable', 'Google didn’t save the file. Please try again later.'],
])

/** Says what went wrong when Google sends the user back without a sheet. */
export function SheetResult() {
  const [params] = useSearchParams()
  // Anybody can write a link with another code, so its text is never shown.
  const error = errors.get(params.get('error') ?? '')

  return error ? <Notice kind="error">{error}</Notice> : null
}
