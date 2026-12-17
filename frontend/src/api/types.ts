import type { components } from './schema'

/** API の型（OpenAPI から自動生成した schema.d.ts の別名）。 */
export type Schemas = components['schemas']
export type Me = Schemas['Me']
