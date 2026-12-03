import { describe, expect, it } from 'vitest'
import { passwordStrength, validateConfirm, validateEmail, validatePassword, validateUsername } from '~/utils/validation'
import { COUNTRY_CODES, searchCountries } from '~/utils/countries'
import { taglineFor, TAGLINES } from '~/utils/constants'

describe('client validation mirrors the server rules', () => {
  it('username', () => {
    expect(validateUsername('ab')).not.toBeNull()
    expect(validateUsername('a'.repeat(21))).not.toBeNull()
    expect(validateUsername('bad name')).not.toBeNull()
    expect(validateUsername('Pilot_01')).toBeNull()
  })
  it('email', () => {
    expect(validateEmail('nope')).not.toBeNull()
    expect(validateEmail('pilot@example.com')).toBeNull()
  })
  it('password and confirm', () => {
    expect(validatePassword('short')).toBe('validation.password_min')
    expect(validatePassword('longenough')).toBeNull()
    expect(validateConfirm('a', 'b')).toBe('validation.password_mismatch')
    expect(validateConfirm('same', 'same')).toBeNull()
  })
  it('strength meter is monotonic-ish and bounded', () => {
    expect(passwordStrength('')).toBe(0)
    expect(passwordStrength('abc')).toBe(0)
    expect(passwordStrength('Sup3rSecret!Long')).toBe(4)
    for (const p of ['a', 'abcdefgh', 'Abcdefgh1', 'Abcdefgh1!xyz']) {
      const s = passwordStrength(p)
      expect(s).toBeGreaterThanOrEqual(0)
      expect(s).toBeLessThanOrEqual(4)
    }
  })
})

describe('countries and taglines', () => {
  it('has the full ISO 3166-1 alpha-2 list', () => {
    expect(COUNTRY_CODES.length).toBe(249)
    expect(new Set(COUNTRY_CODES).size).toBe(249)
  })
  it('search finds by name and exact code', () => {
    expect(searchCountries('malay', 'en').map((c) => c.code)).toContain('MY')
    expect(searchCountries('my', 'en')[0]?.code).toBeDefined()
    expect(searchCountries('jp', 'en').map((c) => c.code)).toContain('JP')
  })
  it('taglines come from one constants file', () => {
    expect(taglineFor('en')).toBe(TAGLINES.primary)
    expect(taglineFor('ms')).toBe('Teka perkataan. Larikan diri dari airlock.')
  })
})
