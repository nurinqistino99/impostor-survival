import { ApiError, errorKey, toApiError } from '~/utils/apiError'

type Query = Record<string, string | number | boolean | undefined | null>

export function useApi() {
  const base = useRuntimeConfig().public.apiBase as string

  async function call<T>(path: string, options: Record<string, unknown> = {}): Promise<T> {
    try {
      return await $fetch<T>(`${base}${path}`, {
        credentials: 'include',
        headers: { Accept: 'application/json' },
        ...options,
      })
    } catch (err) {
      throw toApiError(err)
    }
  }

  return {
    get: <T>(path: string, query?: Query) => call<T>(path, { method: 'GET', query }),
    post: <T>(path: string, body?: unknown) => call<T>(path, { method: 'POST', body: body ?? {} }),
    patch: <T>(path: string, body?: unknown) => call<T>(path, { method: 'PATCH', body: body ?? {} }),
    del: <T>(path: string, body?: unknown) => call<T>(path, { method: 'DELETE', body: body ?? {} }),
  }
}

/** Translate an API error code into the current language. */
export function useErrorText() {
  const { t, te } = useI18n()
  return (err: unknown): string => {
    const e = err instanceof ApiError ? err : toApiError(err)
    const text = t(errorKey(e.code, (k) => te(k)))
    if (e.status === 429 && e.retryAfter) return `${text} ${t('errors.retry_in', { seconds: e.retryAfter })}`
    return text
  }
}
