import { type ComponentProps, type ReactNode, useId } from 'react'
import styles from './Fields.module.css'

type FieldProps<Value> = {
  label: string
  value: Value
  onChange: (value: Value) => void
  /** What is wrong with the value, such as the message of the backend. */
  error?: string
}

type Extra<Element extends 'input' | 'select'> = Omit<
  ComponentProps<Element>,
  'id' | 'className' | 'type' | 'value' | 'onChange'
>

/** Connects a label and an error to a field, also for screen readers. */
function useField(error: string | undefined) {
  const id = useId()
  const errorId = `${id}-error`
  return {
    id,
    attributes: {
      id,
      'aria-invalid': error ? true : undefined,
      'aria-describedby': error ? errorId : undefined,
    },
    message: error && (
      <p id={errorId} className={styles.error}>
        {error}
      </p>
    ),
  }
}

function Labelled(props: { id: string; label: string; children: ReactNode }) {
  return (
    <div className={styles.field}>
      <label htmlFor={props.id} className={styles.label}>
        {props.label}
      </label>
      {props.children}
    </div>
  )
}

function InputField({
  type,
  label,
  value,
  onChange,
  error,
  ...rest
}: FieldProps<string> & Extra<'input'> & { type: 'text' | 'date' }) {
  const { id, attributes, message } = useField(error)
  return (
    <Labelled id={id} label={label}>
      <input
        {...rest}
        {...attributes}
        type={type}
        className={styles.input}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
      {message}
    </Labelled>
  )
}

export function TextField(props: FieldProps<string> & Extra<'input'>) {
  return <InputField {...props} type="text" />
}

/** Its value is a day such as `2026-12-10`, or empty. */
export function DateField(props: FieldProps<string> & Extra<'input'>) {
  // The backend refuses other years, which are typing mistakes.
  return <InputField min="2000-01-01" max="2099-12-31" {...props} type="date" />
}

type Option = {
  value: string
  label: string
  /** The heading that it is under. Options with the same one are together. */
  group?: string
}

type SelectProps = FieldProps<string> &
  Extra<'select'> & { options: readonly Option[] }

export function SelectField({
  label,
  value,
  onChange,
  error,
  options,
  ...rest
}: SelectProps) {
  const { id, attributes, message } = useField(error)
  return (
    <Labelled id={id} label={label}>
      <select
        {...rest}
        {...attributes}
        className={styles.input}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      >
        {Array.from(
          Map.groupBy(options, ({ group }) => group),
          ([group, options]) => {
            const items = options.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))
            if (group === undefined) return items
            return (
              <optgroup key={group} label={group}>
                {items}
              </optgroup>
            )
          },
        )}
      </select>
      {message}
    </Labelled>
  )
}

export function CheckboxField({
  label,
  value,
  onChange,
  error,
  hint,
  ...rest
}: FieldProps<boolean> & Extra<'input'> & { hint?: string }) {
  const { id, attributes, message } = useField(error)
  const hintId = `${id}-hint`
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.checkbox}>
        <input
          {...rest}
          {...attributes}
          aria-describedby={
            [hint && hintId, attributes['aria-describedby']]
              .filter(Boolean)
              .join(' ') || undefined
          }
          type="checkbox"
          checked={value}
          onChange={(event) => onChange(event.target.checked)}
        />
        {label}
      </label>
      {hint && (
        <p id={hintId} className={styles.hint}>
          {hint}
        </p>
      )}
      {message}
    </div>
  )
}
