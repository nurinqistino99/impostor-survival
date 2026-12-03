import type { CharacterId } from '~/utils/constants'

export interface Preferences {
  tutorial_completed: boolean
  sound: boolean
  volume: number
  particles: boolean
  screen_shake: boolean
  reduce_motion: boolean | null
}

export interface UserProfile {
  kind: 'user'
  email: string
  player_id: string
  username: string
  selected_character: CharacterId
  country_code: string | null
  language: 'en' | 'ms'
  preferences: Preferences
  total_games: number
  total_wins: number
  total_losses: number
  total_score: number
  win_rate: number
  created_at: string
}

export interface GuestProfile {
  kind: 'guest'
  display_name: string
  selected_character: CharacterId
  country_code: string | null
  language: 'en' | 'ms'
  preferences: Preferences
  expires_at: string
}

export type GameStatus = 'in_progress' | 'won' | 'lost' | 'abandoned'

export interface GameSummary {
  id: string
  status: GameStatus
  category: string
  word_length: number
  lives: number
  max_lives: number
  wrong_guesses: number
  scan_used: boolean
  hint_used: boolean
  score: number | null
  station_index: number
  selected_character: CharacterId
  started_at: string
  completed_at: string | null
  secret_word: string | null
}

export interface GameMove {
  move_number: number
  action: 'letter' | 'word' | 'scan' | 'hint' | 'sabotage' | 'abandon' | 'timeout'
  input: string
  result: Record<string, unknown>
  created_at: string
}

export interface GameView extends GameSummary {
  pattern: (string | null)[]
  guessed_letters: string[]
  correct_letters: string[]
  wrong_letters: string[]
  scan_letter: string | null
  scan_count: number | null
  scan_available: boolean
  scan_unavailable_reason: string | null
  hint_text: string | null
  hint_available: boolean
  hint_unavailable_reason: string | null
  hint_min_wrong_guesses: number
  locked_letter: string | null
  station_name: string
  owner_type: 'user' | 'guest'
  deadline_at: string | null
  time_limit_seconds: number | null
  seconds_left: number | null
  time_bonus_per_second: number
  moves?: GameMove[]
}

export interface AchievementInfo {
  code: string
  name: string
  description: string
  unlocked: boolean
  awarded_at: string | null
}

export interface SummaryStats {
  total_games: number
  total_wins: number
  total_losses: number
  win_rate: number
  total_score: number | null
  current_streak: number
  rank: number | null
  guest_games_left?: number | null
}

export interface Summary {
  kind: 'user' | 'guest'
  stats: SummaryStats
  recent_games: GameSummary[]
  active_game: GameSummary | null
  achievements: AchievementInfo[]
}

export interface LeaderboardRow {
  rank: number
  username: string
  player_id: string
  selected_character: CharacterId
  country_code: string | null
  total_wins: number
  total_games: number
  win_rate: number
  total_score: number
  is_me: boolean
}

export interface LeaderboardResponse {
  items: LeaderboardRow[]
  total: number
  page: number
  page_size: number
  podium: LeaderboardRow[]
  my_rank: LeaderboardRow | null
}