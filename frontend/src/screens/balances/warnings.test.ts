import { expect, test } from 'vitest'
import { findWarning } from './warnings.ts'

const now = new Date('2026-12-20T12:00:00Z')
const relink = 'Link the bank again in Settings.'

test.each([
  {
    name: 'a healthy account',
    account: {
      last_sync_error: null,
      consent: { status: 'healthy', valid_until: '2027-06-01T10:00:00Z' },
    },
    warning: null,
  },
  {
    name: 'an account without a bank',
    account: { last_sync_error: null, consent: null },
    warning: null,
  },
  {
    name: 'a consent that ends soon',
    account: {
      last_sync_error: null,
      consent: { status: 'expiring', valid_until: '2026-12-31T10:00:00Z' },
    },
    warning: {
      kind: 'warning',
      messages: [`Access to the bank ends on 31 Dec 2026. ${relink}`],
    },
  },
  {
    name: 'a consent that ended',
    account: {
      last_sync_error: null,
      consent: { status: 'expired', valid_until: '2026-12-19T10:00:00Z' },
    },
    warning: {
      kind: 'danger',
      messages: [`Access to the bank ended on 19 Dec 2026. ${relink}`],
    },
  },
  {
    name: 'a consent that the bank ended early',
    account: {
      last_sync_error: null,
      consent: { status: 'expired', valid_until: '2027-06-01T10:00:00Z' },
    },
    warning: {
      kind: 'danger',
      messages: [`The bank ended the access early. ${relink}`],
    },
  },
  {
    name: 'a failed sync, and a consent that ends soon',
    account: {
      last_sync_error: 'No answer.',
      consent: { status: 'expiring', valid_until: '2026-12-31T10:00:00Z' },
    },
    warning: {
      kind: 'danger',
      messages: [
        'The last sync failed. No answer.',
        `Access to the bank ends on 31 Dec 2026. ${relink}`,
      ],
    },
  },
] as const)('$name', ({ account, warning }) => {
  expect(findWarning(account, now)).toEqual(warning)
})
