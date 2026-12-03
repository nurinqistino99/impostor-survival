<script setup lang="ts">
import type { GameView, Summary } from '~/types/api'
import { useAuthStore } from '~/stores/auth'
import { useToastStore } from '~/stores/toast'
import { STATIONS } from '~/utils/constants'
import { ApiError } from '~/utils/apiError'

definePageMeta({ access: 'player' })

const { t } = useI18n()
useHead({ title: () => t('lobby.title') })
const auth = useAuthStore()
const toast = useToastStore()
const api = useApi()
const errorText = useErrorText()
const sound = useSound()

const summary = ref<Summary | null>(null)
const loadError = ref<string | null>(null)
const busy = ref(false)
const confirmAbandon = ref(false)
const pose = ref<'wave' | 'idle'>('wave')
const tutorialOpen = ref(false)

async function load() {
  loadError.value = null
  try {
    summary.value = await api.get<Summary>('/users/me/summary')
  } catch (err) {
    loadError.value = errorText(err)
  }
}

onMounted(() => {
  void load()
  if (!auth.preferences.tutorial_completed) tutorialOpen.value = true
  setTimeout(() => (pose.value = 'idle'), 2800)
})

async function launch() {
  if (busy.value) return
  busy.value = true
  sound.blip()
  try {
    const { game } = await api.post<{ game: GameView }>('/games')
    await navigateTo(`/game/${game.id}`)
  } catch (err) {
    toast.error(errorText(err))
    if (err instanceof ApiError && err.code === 'guest_limit') await load()
  } finally {
    busy.value = false
  }
}

async function resume() {
  if (summary.value?.active_game) await navigateTo(`/game/${summary.value.active_game.id}`)
}

async function abandonAndStart() {
  const active = summary.value?.active_game
  if (!active || busy.value) return
  busy.value = true
  try {
    await api.post(`/games/${active.id}/abandon`)
    confirmAbandon.value = false
    const { game } = await api.post<{ game: GameView }>('/games')
    await navigateTo(`/game/${game.id}`)
  } catch (err) {
    toast.error(errorText(err))
    await load()
  } finally {
    busy.value = false
  }
}

const stats = computed(() => summary.value?.stats)
const guestLocked = computed(
  () => auth.isGuest && !summary.value?.active_game && summary.value?.stats.guest_games_left === 0,
)
const unlocked = computed(() => (summary.value?.achievements ?? []).filter((a) => a.unlocked))
</script>

<template>
  <div class="space-y-8">
    <div v-if="auth.isGuest" class="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-300/40 bg-amber-400/10 px-4 py-3 text-sm">
      <span>{{ t('guest.banner', { name: auth.displayName }) }}</span>
      <NuxtLink to="/register" class="btn btn-primary btn-sm">{{ t('nav.create_account') }}</NuxtLink>
    </div>

    <section class="grid items-center gap-8 md:grid-cols-[1fr_1.2fr]">
      <div class="flex flex-col items-center">
        <div class="anim-breathe"><CharacterSvg :character="auth.character" :pose="pose" :size="170" /></div>
        <div class="platform" aria-hidden="true" />
      </div>
      <div class="space-y-4">
        <p class="text-sm uppercase tracking-[0.3em] text-sky-300">{{ t('lobby.title') }}</p>
        <h1 class="flex flex-wrap items-center gap-3 font-display text-3xl font-bold">
          {{ t('lobby.welcome', { name: auth.displayName }) }}
          <FlagIcon :code="auth.country" size="1.6rem" />
        </h1>
        <p v-if="auth.user" class="font-mono text-sm text-white/70">🔒 {{ auth.user.player_id }}</p>
        <div class="flex flex-wrap gap-2">
          <NuxtLink to="/character" class="btn btn-ghost btn-sm">{{ t('lobby.change_character') }}</NuxtLink>
          <button class="btn btn-ghost btn-sm" @click="tutorialOpen = true">❓ {{ t('arena.how_to_play') }}</button>
        </div>

        <div class="pt-2">
          <div v-if="!summary && !loadError" class="skeleton h-16 w-64" />
          <template v-else-if="summary?.active_game">
            <button v-ripple class="btn btn-primary anim-pulse px-10 py-5 text-xl" :disabled="busy" @click="resume">
              ▶ {{ t('lobby.resume') }}
            </button>
            <p class="mt-3 text-sm text-white/70">
              {{ t('lobby.resume_info', {
                category: summary.active_game.category,
                lives: summary.active_game.lives,
                station: t(`stations.${STATIONS[summary.active_game.station_index]}`),
              }) }}
            </p>
            <button class="mt-2 text-sm text-rose-300 underline-offset-2 hover:underline" :disabled="busy" @click="confirmAbandon = true">
              {{ t('lobby.abandon_new') }}
            </button>
          </template>
          <div v-else-if="guestLocked" class="glass max-w-md space-y-3 p-5">
            <p class="font-display text-lg font-bold text-amber-200">🔒 {{ t('lobby.guest_used_title') }}</p>
            <p class="text-sm text-white/75">{{ t('lobby.guest_used_body') }}</p>
            <NuxtLink to="/register" class="btn btn-primary anim-pulse">{{ t('nav.create_account') }}</NuxtLink>
          </div>
          <button v-else v-ripple class="btn btn-primary anim-pulse px-12 py-5 text-xl" :disabled="busy" @click="launch">
            🚀 {{ busy ? t('common.working') : t('lobby.launch') }}
          </button>
        </div>
      </div>
    </section>

    <div v-if="loadError" class="glass flex items-center justify-between p-4" role="alert">
      <span>{{ loadError }}</span>
      <button class="btn btn-ghost btn-sm" @click="load">{{ t('common.retry') }}</button>
    </div>

    <section class="grid grid-cols-2 gap-3 md:grid-cols-4 lg:grid-cols-7" :aria-label="t('lobby.stats')">
      <template v-if="stats">
        <StatCard :label="t('stats.games')" :value="stats.total_games" icon="🎮" />
        <StatCard :label="t('stats.wins')" :value="stats.total_wins" icon="🏁" />
        <StatCard :label="t('stats.losses')" :value="stats.total_losses" icon="💥" />
        <StatCard :label="t('stats.win_rate')" :value="stats.win_rate" suffix="%" icon="📈" />
        <StatCard :label="t('stats.score')" :value="stats.total_score" icon="⭐" />
        <StatCard :label="t('stats.streak')" :value="stats.current_streak" icon="🔥" />
        <StatCard :label="t('stats.rank')" :value="stats.rank" icon="🏆" />
      </template>
      <template v-else-if="!loadError">
        <div v-for="n in 7" :key="n" class="skeleton h-20" />
      </template>
    </section>

    <section class="grid gap-6 lg:grid-cols-2">
      <div class="glass p-5">
        <div class="mb-3 flex items-center justify-between">
          <h2 class="font-display text-lg font-bold">{{ t('lobby.recent') }}</h2>
          <NuxtLink to="/history" class="text-sm text-sky-300 hover:underline">{{ t('lobby.view_all') }}</NuxtLink>
        </div>
        <ul v-if="summary?.recent_games.length" class="space-y-2">
          <li v-for="g in summary.recent_games" :key="g.id" class="flex items-center gap-3 rounded-xl bg-white/5 px-3 py-2 text-sm">
            <GameResultBadge :status="g.status" />
            <span class="flex-1">{{ g.category }} · <span class="font-mono">{{ g.secret_word }}</span></span>
            <span class="font-semibold">{{ g.score ?? 0 }}</span>
          </li>
        </ul>
        <p v-else-if="summary" class="text-sm text-white/60">{{ t('lobby.no_games') }}</p>
        <div v-else class="space-y-2"><div v-for="n in 3" :key="n" class="skeleton h-9" /></div>
      </div>

      <div class="glass p-5">
        <div class="mb-3 flex items-center justify-between">
          <h2 class="font-display text-lg font-bold">{{ t('lobby.achievements') }}</h2>
          <NuxtLink v-if="auth.isUser" to="/profile" class="text-sm text-sky-300 hover:underline">{{ t('lobby.view_all') }}</NuxtLink>
        </div>
        <p v-if="auth.isGuest" class="text-sm text-white/60">{{ t('guest.achievements_locked') }}</p>
        <div v-else-if="summary" class="flex flex-wrap gap-2">
          <span v-for="a in unlocked" :key="a.code" class="rounded-full border border-yellow-300/50 bg-yellow-300/10 px-3 py-1 text-xs">
            🏅 {{ t(`achievements.${a.code}.name`) }}
          </span>
          <span v-if="!unlocked.length" class="text-sm text-white/60">{{ t('lobby.no_achievements') }}</span>
        </div>
        <div class="mt-5 flex flex-wrap gap-3">
          <NuxtLink to="/leaderboard" class="btn btn-ghost btn-sm">🏆 {{ t('nav.leaderboard') }}</NuxtLink>
        </div>
      </div>
    </section>

    <TutorialModal v-model="tutorialOpen" @start="summary?.active_game ? resume() : launch()" />
    <ConfirmModal
      v-model="confirmAbandon"
      :title="t('lobby.abandon_title')"
      :body="t('lobby.abandon_body')"
      :confirm-text="t('lobby.abandon_confirm')"
      danger
      :busy="busy"
      @confirm="abandonAndStart"
    />
  </div>
</template>

<style scoped>
.platform {
  margin-top: -10px;
  width: 220px;
  height: 34px;
  border-radius: 50%;
  background: radial-gradient(ellipse at center, rgba(61, 214, 255, 0.55), rgba(177, 92, 255, 0.25) 55%, transparent 72%);
  box-shadow: 0 0 40px rgba(61, 214, 255, 0.45);
  animation: pulse-platform 3s ease-in-out infinite;
}
@keyframes pulse-platform {
  0%, 100% { opacity: 0.75; }
  50% { opacity: 1; }
}
</style>