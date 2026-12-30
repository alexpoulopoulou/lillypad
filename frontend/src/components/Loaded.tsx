import type { ReactNode } from 'react'
import styles from './Loaded.module.css'
import { LoadError, Loading } from './States.tsx'

/** The part of a query that this needs. A query with pages has it too. */
type Query<Data> = {
  data: Data | undefined
  error: Error | null
  isFetching: boolean
  isPlaceholderData: boolean
  refetch: () => unknown
}

type Props<Data> = {
  query: Query<Data>
  /** For the layout of the content. */
  className?: string
  children: (data: Data) => ReactNode
}

/** Shows the data of a screen, or that it is loading or can't be loaded. */
export function Loaded<Data>({ query, className = '', children }: Props<Data>) {
  const { data, error, isFetching, isPlaceholderData, refetch } = query

  if (data !== undefined) {
    return (
      <div
        className={`${styles.content} ${className}`}
        aria-busy={isPlaceholderData}
      >
        {children(data)}
      </div>
    )
  }
  if (!error) return <Loading />
  return (
    <LoadError
      error={error}
      retrying={isFetching}
      onRetry={() => void refetch()}
    />
  )
}
