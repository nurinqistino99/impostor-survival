import { describe, expect, it } from 'vitest'
import { ApiError, errorKey, toApiError } from '~/utils/apiError'

const headers = (retry: string | null) => ({ get: (n: string) => (n.toLowerCase() === 'retry-after' ? retry : null) })

describe('toApiError', () => {
  it('reads code and message from the backend body', () => {
    const e = toApiError({ status: 409, data: { code: 'letter_locked', message: 'Locked.' } })
    expect(e).toBeInstanceOf(ApiError)
    expect([e.status, e.code, e.message]).toEqual([409, 'letter_locked', 'Locked.'])
  })

  it('reads Retry-After on 429', () => {
    const e = toApiError({ response: { status: 429, headers: headers('42') }, data: { code: 'rate_limited' } })
    expect(e.retryAfter).toBe(42)
  })

  it('maps missing bodies to stable codes', () => {
    expect(toApiError({}).code).toBe('network_error')
    expect(toApiError({ statusCode: 401 }).code).toBe('not_authenticated')
    expect(toApiError({ status: 500, data: '<html>stack trace</html>' }).code).toBe('internal_error')
  })

  it('never exposes raw server text as the message', () => {
    expect(toApiError({ status: 500, data: 'Traceback ...' }).message).toBe('Request failed.')
  })
})

describe('errorKey', () => {
  it('uses the specific key when translated, else generic', () => {
    const known = new Set(['errors.letter_locked'])
    expect(errorKey('letter_locked', (k) => known.has(k))).toBe('errors.letter_locked')
    expect(errorKey('something_new', (k) => known.has(k))).toBe('errors.generic')
  })
})
