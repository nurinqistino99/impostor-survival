import type { CharacterId } from './constants'

export interface CharacterStyle {
  id: CharacterId
  body: string
  shade: string
  glow: string
}

export const CHARACTERS: Record<CharacterId, CharacterStyle> = {
  red_shadow: { id: 'red_shadow', body: '#e11d48', shade: '#7f0d2a', glow: '#ff3d6e' },
  blue_guardian: { id: 'blue_guardian', body: '#2f7cf6', shade: '#163f86', glow: '#3dd6ff' },
  purple_phantom: { id: 'purple_phantom', body: '#9d4dff', shade: '#55208f', glow: '#d6a8ff' },
  green_phantom: { id: 'green_phantom', body: '#22c55e', shade: '#11683a', glow: '#39ff9f' },
  yellow_explorer: { id: 'yellow_explorer', body: '#f5c518', shade: '#9a7406', glow: '#ffe580' },
  black_agent: { id: 'black_agent', body: '#262b3d', shade: '#0d0f18', glow: '#3dd6ff' },
}

export function characterStyle(id: string | null | undefined): CharacterStyle {
  return CHARACTERS[(id ?? 'red_shadow') as CharacterId] ?? CHARACTERS.red_shadow
}
