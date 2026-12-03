import { describe, expect, it } from 'vitest'
import en from '../i18n/locales/en.json'
import ms from '../i18n/locales/ms.json'

type Tree = { [k: string]: string | Tree }

function flatten(tree: Tree, prefix = ''): Record<string, string> {
  const out: Record<string, string> = {}
  for (const [k, v] of Object.entries(tree)) {
    const key = prefix ? `${prefix}.${k}` : k
    if (typeof v === 'string') out[key] = v
    else Object.assign(out, flatten(v, key))
  }
  return out
}

const EN = flatten(en as Tree)
const MS = flatten(ms as Tree)

describe('i18n', () => {
  it('EN and MS have exactly the same keys', () => {
    expect(Object.keys(MS).sort()).toEqual(Object.keys(EN).sort())
  })

  it('no empty strings', () => {
    for (const [k, v] of Object.entries({ ...EN, ...MS })) expect(v.trim(), k).not.toBe('')
  })

  it('no vue-i18n special characters that break compilation', () => {
    for (const [k, v] of Object.entries({ ...EN, ...MS })) {
      expect(v.includes('@'), k).toBe(false)
      expect(v.includes('|'), k).toBe(false)
    }
  })

  it('placeholders match between languages', () => {
    const ph = (s: string) => (s.match(/\{\w+\}/g) ?? []).sort().join(',')
    for (const k of Object.keys(EN)) expect(ph(MS[k]!), k).toBe(ph(EN[k]!))
  })

  it('every game error code from the backend has a translation', () => {
    const codes = [
      'invalid_letter', 'invalid_word', 'word_length_mismatch', 'letter_already_guessed', 'letter_locked',
      'game_over', 'scan_used', 'hint_used', 'hint_locked', 'daily_game_limit', 'conflict', 'not_found',
      'not_authenticated', 'account_required', 'rate_limited', 'invalid_credentials', 'too_many_attempts',
    ]
    for (const c of codes) expect(EN[`errors.${c}`], c).toBeTruthy()
  })
})
