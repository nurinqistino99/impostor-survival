import { EMAIL_RE, PASSWORD_MIN, USERNAME_RE } from './constants'

export type FieldErrors = Record<string, string>

export function validateUsername(value: string): string | null {
  return USERNAME_RE.test(value.trim()) ? null : 'validation.username'
}

export function validateEmail(value: string): string | null {
  const v = value.trim()
  return v.length <= 254 && EMAIL_RE.test(v) ? null : 'validation.email'
}

export function validatePassword(value: string): string | null {
  if (value.length < PASSWORD_MIN) return 'validation.password_min'
  if (value.length > 128) return 'validation.password_max'
  return null
}

export function validateConfirm(password: string, confirm: string): string | null {
  return password === confirm ? null : 'validation.password_mismatch'
}

/** 0 (very weak) to 4 (strong). Only a UI hint; the server enforces the rules. */
export function passwordStrength(value: string): number {
  if (!value) return 0
  let score = 0
  if (value.length >= PASSWORD_MIN) score++
  if (value.length >= 12) score++
  if (/[a-z]/.test(value) && /[A-Z]/.test(value)) score++
  if (/\d/.test(value)) score++
  if (/[^A-Za-z0-9]/.test(value)) score++
  return Math.min(4, Math.max(value.length >= PASSWORD_MIN ? 1 : 0, score - 1))
}
