/**
 * Cliente HTTP centralizado.
 *
 * - Envía y recibe cookies (`credentials: 'include'`).
 * - Ante un `401` intenta renovar el access token una sola vez y reintenta la petición.
 * - Los errores se normalizan en `ApiError` con detalle tipado.
 */

export interface ApiErrorPayload {
  detail?: string | { msg?: string; loc?: (string | number)[] }[]
}

export class ApiError extends Error {
  readonly status: number
  readonly payload: ApiErrorPayload | undefined

  constructor(status: number, message: string, payload?: ApiErrorPayload) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.payload = payload
  }
}

const API_BASE = '/api/v1'

let refreshPromise: Promise<boolean> | null = null

async function refreshSession(): Promise<boolean> {
  refreshPromise ??= (async () => {
    try {
      const response = await fetch(`${API_BASE}/auth/refresh`, {
        method: 'POST',
        credentials: 'include',
      })
      return response.ok
    } catch {
      return false
    } finally {
      // Libera el refresh en curso para que la siguiente llamada pueda reintentar.
      queueMicrotask(() => {
        refreshPromise = null
      })
    }
  })()
  return refreshPromise
}

function extractMessage(payload: ApiErrorPayload | undefined, fallback: string): string {
  const detail = payload?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0]
    if (first?.msg) return first.msg
  }
  return fallback
}

async function parseBody(response: Response): Promise<ApiErrorPayload | undefined> {
  try {
    return (await response.json()) as ApiErrorPayload
  } catch {
    return undefined
  }
}

export interface RequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown
  /** No reintentar tras un refresh (evita bucles en endpoints públicos). */
  skipRefresh?: boolean
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, skipRefresh = false, headers, ...init } = options

  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: 'include',
    headers: {
      ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      ...headers,
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })

  if (response.status === 401 && !skipRefresh) {
    const renewed = await refreshSession()
    if (renewed) {
      return request<T>(path, { ...options, skipRefresh: true })
    }
  }

  if (!response.ok) {
    const payload = await parseBody(response)
    throw new ApiError(
      response.status,
      extractMessage(payload, `Error ${response.status}`),
      payload,
    )
  }

  if (response.status === 204) {
    return undefined as T
  }
  return (await response.json()) as T
}

export const api = {
  get: <T>(path: string) => request<T>(path, { method: 'GET' }),
  post: <T>(path: string, body?: unknown) => request<T>(path, { method: 'POST', body }),
  patch: <T>(path: string, body?: unknown) => request<T>(path, { method: 'PATCH', body }),
  put: <T>(path: string, body?: unknown) => request<T>(path, { method: 'PUT', body }),
  delete: <T>(path: string) => request<T>(path, { method: 'DELETE' }),
}

/** Comprueba si la sesión sigue viva sin propagar errores. */
export async function isSessionAlive(): Promise<boolean> {
  try {
    await request<unknown>('/auth/me', { method: 'GET', skipRefresh: true })
    return true
  } catch {
    return false
  }
}
