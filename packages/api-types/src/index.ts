// Hand-written convenience aliases over the generated schema.
// Regenerate schema.ts with `make gen-api`; never edit it by hand.
import type { components, operations, paths } from './schema';

export type { components, operations, paths };

type Schemas = components['schemas'];

export type ErrorResponse = Schemas['ErrorResponse'];
export type ErrorBody = Schemas['ErrorBody'];
export type MetaResponse = Schemas['MetaResponse'];
export type ApiRole = Schemas['Role'];
