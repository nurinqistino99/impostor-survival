export class ApiError extends Error {
  status: number
  code: string
  retryAfter: number | null

  constructor(status: number, code: string, message: string, retryAfter: number | null = null) {
    super(message)
    this.status = status
    this.code = code
    this.retryAfter = retryAfter
  }
}

interface FetchLikeError {
  status?: number
  statusCode?: number
  data?: unknown
  response?: { status?: number; headers?: { get(name: string): string | null } }
}

export function toApiError(err: unknown): ApiError {
  if (err instanceof ApiError) return err
  const e = (err ?? {}) as FetchLikeError
  const status = e.status ?? e.statusCode ?? e.response?.status ?? 0
  const data = (e.data ?? {}) as { code?: unknown; message?: unknown }
  const retryRaw = e.response?.headers?.get('retry-after') ?? null
  const retryAfter = retryRaw && /^\d+$/.test(retryRaw) ? Number(retryRaw) : null
  let code = typeof data.code === 'string' ? data.code : ''
  if (!code) {
    if (status === 0) code = 'network_error'
    else if (status === 401) code = 'not_authenticated'
    else if (status === 403) code = 'forbidden'
    else if (status === 404) code = 'not_found'
    else if (status === 429) code = 'rate_limited'
    else code = 'internal_error'
  }
  const message = typeof data.message === 'string' ? data.message : 'Request failed.'
  return new ApiError(status, code, message, retryAfter)
}

/** Translation key for an error code; unknown codes fall back to a generic message. */
export function errorKey(code: string, hasKey: (key: string) => boolean): string {
  const key = `errors.${code}`
  return hasKey(key) ? key : 'errors.generic'
}
