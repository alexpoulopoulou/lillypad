import { useMutation } from '@tanstack/react-query'
import { api, load } from '../../api/client.ts'
import { Button } from '../../components/Button.tsx'
import { Card } from '../../components/Card.tsx'
import { Form } from '../../components/Form.tsx'

type Props = { id: string; onDone: () => void }

/** Offers to use a new rule for the transactions that are already there. */
export function ApplyRule({ id, onDone }: Props) {
  const apply = useMutation({
    mutationFn: () =>
      load(
        api.POST('/api/v1/rules/{rule_id}/apply', {
          params: { path: { rule_id: id } },
        }),
      ),
  })

  if (apply.data) {
    const { changed } = apply.data
    return (
      <Card title="Done">
        <Form
          onSubmit={onDone}
          actions={<Button type="submit">Continue</Button>}
        >
          <p role="status">
            {changed === 1
              ? '1 transaction now has a category.'
              : `${changed} transactions now have a category.`}
          </p>
        </Form>
      </Card>
    )
  }

  return (
    <Card title="The rule is saved">
      <Form
        onSubmit={() => apply.mutate()}
        error={apply.error}
        actions={
          <>
            <Button type="submit" busy={apply.isPending}>
              Apply it to them
            </Button>
            <Button look="quiet" onClick={onDone}>
              Not now
            </Button>
          </>
        }
      >
        <p>Should it also sort the uncategorised transactions so far?</p>
      </Form>
    </Card>
  )
}
