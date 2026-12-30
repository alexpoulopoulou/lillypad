import type { Schema } from '../../api/types.ts'
import { formatDayOfTime } from '../../format/dates.ts'

type Account = Pick<Schema<'AccountCard'>, 'consent' | 'last_sync_error'>

type Warning = { kind: 'warning' | 'danger'; messages: string[] }

/** Tells what is wrong with an account, or `null` if it needs nothing. */
export function findWarning(
  { consent, last_sync_error: error }: Account,
  now: Date,
): Warning | null {
  const messages: string[] = []
  if (error) messages.push(`The last sync failed. ${error}`)
  if (consent && consent.status !== 'healthy') {
    messages.push(
      `${describeConsent(consent, now)} Link the bank again in Settings.`,
    )
  }
  if (messages.length === 0) return null
  const isUrgent = error !== null || consent?.status === 'expired'
  return { kind: isUrgent ? 'danger' : 'warning', messages }
}

/** Tells when the access to a bank ends or ended. */
export function describeConsent(
  consent: Schema<'ConsentInfo'>,
  now: Date,
): string {
  const day = formatDayOfTime(consent.valid_until)
  if (consent.status === 'healthy') return `Access to the bank until ${day}.`
  if (consent.status === 'expiring') return `Access to the bank ends on ${day}.`
  // A bank can end it early, and then the planned day is still to come.
  return new Date(consent.valid_until) > now
    ? 'The bank ended the access early.'
    : `Access to the bank ended on ${day}.`
}
