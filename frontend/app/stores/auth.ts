import { defineStore } from 'pinia'
import type { GuestProfile, Preferences, UserProfile } from '~/types/api'
import { ApiError } from '~/utils/apiError'

export type AuthStatus = 'unknown' | 'anonymous' | 'guest' | 'user'

export const DEFAULT_PREFERENCES: Preferences = {
  tutorial_completed: false,
  sound: false,
  volume: 70,
  particles: true,
  screen_shake: true,
  reduce_motion: null,
}

const LOCAL_UI_KEY = 'imp_ui_prefs'

function readLocalPrefs(): Partial<Preferences> {
  try {
    const raw = localStorage.getItem(LOCAL_UI_KEY)
    if (!raw) return {}
    const data = JSON.parse(raw) as Partial<Preferences>
    const out: Partial<Preferences> = {}
    if (typeof data.sound === 'boolean') out.sound = data.sound
    if (typeof data.volume === 'number') out.volume = data.volume
    if (typeof data.particles === 'boolean') out.particles = data.particles
    if (typeof data.screen_shake === 'boolean') out.screen_shake = data.screen_shake
    if (typeof data.reduce_motion === 'boolean' || data.reduce_motion === null) out.reduce_motion = data.reduce_motion
    return out
  } catch {
    return {}
  }
}

export const useAuthStore = defineStore('auth', {
  state: () => ({
    status: 'unknown' as AuthStatus,
    user: null as UserProfile | null,
    guest: null as GuestProfile | null,
    visitorPrefs: { ...DEFAULT_PREFERENCES } as Preferences,
    loading: false,
  }),
  getters: {
    isUser: (s) => s.status === 'user',
    isGuest: (s) => s.status === 'guest',
    isPlayer: (s) => s.status === 'user' || s.status === 'guest',
    profile: (s): UserProfile | GuestProfile | null => s.user ?? s.guest,
    displayName: (s) => s.user?.username ?? s.guest?.display_name ?? '',
    character: (s) => s.user?.selected_character ?? s.guest?.selected_character ?? 'red_shadow',
    country: (s) => s.user?.country_code ?? s.guest?.country_code ?? null,
    language: (s) => s.user?.language ?? s.guest?.language ?? null,
    preferences(s): Preferences {
      return { ...DEFAULT_PREFERENCES, ...(s.user?.preferences ?? s.guest?.preferences ?? s.visitorPrefs) }
    },
  },
  actions: {
    setUser(user: UserProfile) {
      this.user = user
      this.guest = null
      this.status = 'user'
    },
    setGuest(guest: GuestProfile) {
      this.guest = guest
      this.user = null
      this.status = 'guest'
    },
    clear() {
      this.user = null
      this.guest = null
      this.status = 'anonymous'
    },
    applyProfile(data: { user?: UserProfile; guest?: GuestProfile }) {
      if (data.user) this.setUser(data.user)
      else if (data.guest) this.setGuest(data.guest)
    },
    async refresh() {
      const api = useApi()
      this.loading = true
      try {
        try {
          const { user } = await api.get<{ user: UserProfile }>('/auth/me')
          this.setUser(user)
          return
        } catch (err) {
          if (!(err instanceof ApiError) || err.status !== 401) throw err
        }
        try {
          const { guest } = await api.get<{ guest: GuestProfile }>('/guest/me')
          this.setGuest(guest)
        } catch (err) {
          if (!(err instanceof ApiError) || err.status !== 401) throw err
          this.clear()
          if (import.meta.client) this.visitorPrefs = { ...DEFAULT_PREFERENCES, ...readLocalPrefs() }
        }
      } finally {
        this.loading = false
      }
    },
    async startGuest() {
      const { guest } = await useApi().post<{ guest: GuestProfile }>('/guest/session')
      this.setGuest(guest)
      return guest
    },
    async logout() {
      try {
        await useApi().post('/auth/logout')
      } finally {
        this.clear()
      }
    },
    /** Save preferences: server for users/guests, local cache for visitors (non-sensitive UI only). */
    async savePreferences(changes: Partial<Preferences> & { language?: 'en' | 'ms' }) {
      if (this.status === 'user' || this.status === 'guest') {
        const data = await useApi().patch<{ user?: UserProfile; guest?: GuestProfile }>('/users/me/preferences', changes)
        this.applyProfile(data)
      } else {
        const { language: _ignored, ...ui } = changes
        this.visitorPrefs = { ...this.visitorPrefs, ...ui }
        try {
          localStorage.setItem(LOCAL_UI_KEY, JSON.stringify({ ...this.visitorPrefs, tutorial_completed: undefined }))
        } catch {
          /* storage unavailable */
        }
      }
    },
    async setCharacter(character: string) {
      const data = await useApi().patch<{ user?: UserProfile; guest?: GuestProfile }>('/users/me/character', { character })
      this.applyProfile(data)
    },
    async setCountry(country_code: string | null) {
      const data = await useApi().patch<{ user?: UserProfile; guest?: GuestProfile }>('/users/me/country', { country_code })
      this.applyProfile(data)
    },
  },
})
