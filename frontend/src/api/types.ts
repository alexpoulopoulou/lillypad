import type { components } from './schema'

/** A type of the API by its name, such as `Schema<'Overview'>`. */
export type Schema<Name extends keyof components['schemas']> =
  components['schemas'][Name]
