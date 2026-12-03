export const TAGLINES = {
  primary: 'Guess the word. Escape the airlock.',
  secondary: 'Six lives. One word. One escape pod.',
  ms: 'Teka perkataan. Larikan diri dari airlock.',
} as const

export const APP_NAME = 'Impostor Survival'

export function taglineFor(locale: string): string {
  return locale === 'ms' ? TAGLINES.ms : TAGLINES.primary
}

export const CHARACTER_IDS = [
  'red_shadow',
  'blue_guardian',
  'purple_phantom',
  'green_phantom',
  'yellow_explorer',
  'black_agent',
] as const

export type CharacterId = (typeof CHARACTER_IDS)[number]

export const STATIONS = ['cafeteria', 'reactor', 'electrical', 'navigation', 'airlock', 'escape_pod'] as const

export const USERNAME_RE = /^[A-Za-z0-9_]{3,20}$/
export const EMAIL_RE = /^[^@\s]{1,64}@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$/
export const PASSWORD_MIN = 8
