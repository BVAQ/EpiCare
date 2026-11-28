import { env } from '@/shared/config/env';

import type { ErrorResponse } from './types';

/** Every non-2xx response becomes an ApiError carrying the backend error envelope. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string;
  readonly details: Record<string, unknown>;

  constructor(status: number, body: ErrorResponse['error']) {
    super(body.message);
    this.name = 'ApiError';
    this.status = status;
    this.code = body.code;
    this.requestId = body.request_id;
    this.details = (body.details ?? {}) as Record<string, unknown>;
  }
}

let authToken: string | null = null;

/**
 * Called by AuthProvider synchronously whenever the session changes, so even
 * the very first query after a reload carries the token. Keeps this module
 * free of React.
 */
export function setAuthToken(token: string | null): void {
  authToken = token;
}

function isErrorEnvelope(value: unknown): value is ErrorResponse {
  if (typeof value !== 'object' || value === null || !('error' in value)) return false;
  const err = (value as { error: unknown }).error;
  return typeof err === 'object' && err !== null && 'code' in err && 'message' in err;
}

export interface RequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown;
}

export async function apiFetch<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, headers, ...rest } = options;
  // Generated per request so a support ticket can be matched to server logs.
  const requestId = crypto.randomUUID();
  const finalHeaders = new Headers(headers);
  finalHeaders.set('Accept', 'application/json');
  finalHeaders.set('X-Request-ID', requestId);
  if (body !== undefined) finalHeaders.set('Content-Type', 'application/json');
  if (authToken) finalHeaders.set('Authorization', `Bearer ${authToken}`);

  let response: Response;
  try {
    response = await fetch(`${env.apiBaseUrl}${path}`, {
      ...rest,
      headers: finalHeaders,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (cause) {
    throw new ApiError(0, {
      code: 'network_error',
      message: 'Không kết nối được máy chủ',
      request_id: requestId,
      details: { cause: String(cause) },
    });
  }

  if (response.status === 204) return undefined as T;

  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    if (isErrorEnvelope(payload)) throw new ApiError(response.status, payload.error);
    // Proxies/gateways can answer without our envelope; normalise it anyway.
    throw new ApiError(response.status, {
      code: 'http_error',
      message: response.statusText || `HTTP ${response.status}`,
      request_id: response.headers.get('X-Request-ID') ?? requestId,
      details: {},
    });
  }
  return payload as T;
}
