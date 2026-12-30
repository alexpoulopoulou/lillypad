// The countries where Enable Banking can link banks.
const codes =
  'AT BE BG CY CZ DE DK EE ES FI FR GB GR HR HU IE IS IT LI LT LU LV MT NL NO PL PT RO SE SI SK'

const names = new Intl.DisplayNames('en', { type: 'region' })

export const countries = codes
  .split(' ')
  .map((code) => ({ value: code, label: names.of(code) ?? code }))
  .toSorted((a, b) => a.label.localeCompare(b.label))
