import { z } from 'zod';

const EnvSchema = z.object({
  VITE_API_BASE_URL: z
    .string()
    .url('VITE_API_BASE_URL must be an absolute URL, e.g. http://localhost:8000')
    .transform((url) => url.replace(/\/+$/, '')),
});

// Fail at startup with a readable message instead of producing requests to "undefined/...".
const parsed = EnvSchema.safeParse(import.meta.env);
if (!parsed.success) {
  throw new Error(
    `Invalid frontend environment:\n${parsed.error.issues
      .map((i) => `  ${i.path.join('.')}: ${i.message}`)
      .join('\n')}\nSee apps/web/.env.example`,
  );
}

export const env = {
  apiBaseUrl: parsed.data.VITE_API_BASE_URL,
} as const;
