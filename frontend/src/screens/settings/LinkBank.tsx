import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api, load } from '../../api/client.ts'
import { openPage } from '../../api/openPage.ts'
import { banksQuery } from '../../api/queries.ts'
import type { Schema } from '../../api/types.ts'
import { Button } from '../../components/Button.tsx'
import { Dialog } from '../../components/Dialog.tsx'
import { SelectField } from '../../components/Fields.tsx'
import { Form } from '../../components/Form.tsx'
import { Loaded } from '../../components/Loaded.tsx'
import { countries } from './countries.ts'
import styles from './List.module.css'

type CustomerType = Schema<'CustomerType'>

const customerTypes: { value: CustomerType; label: string }[] = [
  { value: 'personal', label: 'Personal' },
  { value: 'business', label: 'Business' },
]

type Props = { onClose: () => void }

/** Asks which bank to link, and then opens the page of the bank. */
export function LinkBank({ onClose }: Props) {
  const [country, setCountry] = useState('GR')
  const banks = useQuery(banksQuery(country))

  return (
    <Dialog title="Link a bank" onClose={onClose}>
      <SelectField
        label="Country"
        value={country}
        onChange={setCountry}
        options={countries}
      />
      <Loaded query={banks}>
        {(banks) => <BankForm key={country} country={country} banks={banks} />}
      </Loaded>
    </Dialog>
  )
}

type FormProps = { country: string; banks: Schema<'BankItem'>[] }

function BankForm({ country, banks }: FormProps) {
  const [name, setName] = useState('')
  const [wanted, setWanted] = useState<CustomerType>('personal')
  const link = useMutation({
    mutationFn: (body: Schema<'NewBankLink'>) =>
      load(api.POST('/api/v1/bank/link', { body })),
    onSuccess: ({ url }) => openPage(url),
  })
  const bank = banks.find((bank) => bank.name === name)
  const possible = customerTypes.filter(({ value }) =>
    bank?.psu_types.includes(value),
  )
  // Many banks have only one of them, and then there is nothing to ask.
  const customerType = possible.length === 1 ? possible[0].value : wanted

  return (
    <Form
      onSubmit={() =>
        link.mutate({ bank: name, country, customer_type: customerType })
      }
      error={link.error}
      actions={
        // It stays busy, because the page of the bank takes a moment to open.
        <Button type="submit" busy={link.isPending || link.isSuccess}>
          Go to the bank
        </Button>
      }
    >
      <SelectField
        label="Bank"
        required
        value={name}
        onChange={setName}
        options={[
          { value: '', label: 'Choose one' },
          ...banks.map(({ name }) => ({ value: name, label: name })),
        ]}
      />
      {possible.length > 1 && (
        <SelectField
          label="Kind of customer"
          value={wanted}
          onChange={(value) =>
            setWanted(value === 'business' ? 'business' : 'personal')
          }
          options={customerTypes}
        />
      )}
      <p className={styles.hint}>
        You sign in on the page of your bank. Lillypad can only read your
        accounts, and never move money.
      </p>
    </Form>
  )
}
