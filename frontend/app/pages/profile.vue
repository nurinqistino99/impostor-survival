<script setup lang="ts">
import type { Summary } from '~/types/api'
import { useAuthStore } from '~/stores/auth'

definePageMeta({ access: 'user' })

const { t, locale } = useI18n()
useHead({ title: () => t('profile.title') })
const auth = useAuthStore()
const api = useApi()
const errorText = useErrorText()
const summary = ref<Summary | null>(null)
const error = ref<string | null>(null)

async function load() {
  error.value = null
  try {
    summary.value = await api.get<Summary>('/users/me/summary')
  } catch (err) {
    error.value = errorText(err)
  }
}
onMounted(load)
</script>

<template>
  <div class="space-y-8">
    <div class="grid gap-6 md:grid-cols-[1fr_2fr]">
      <CrewIdCard />
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <template v-if="summary">
          <StatCard :label="t('stats.games')" :value="summary.stats.total_games" />
          <StatCard :label="t('stats.wins')" :value="summary.stats.total_wins" />
          <StatCard :label="t('stats.score')" :value="summary.stats.total_score" />
          <StatCard :label="t('stats.rank')" :value="summary.stats.rank" />
        </template>
        <template v-else-if="!error"><div v-for="n in 4" :key="n" class="skeleton h-20" /></template>
      </div>
    </div>

    <div v-if="error" class="glass flex items-center justify-between p-4" role="alert">
      <span>{{ error }}</span>
      <button class="btn btn-ghost btn-sm" @click="load">{{ t('common.retry') }}</button>
    </div>

    <section>
      <h2 class="mb-4 font-display text-xl font-bold neon-text">{{ t('profile.trophies') }}</h2>
      <div class="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
        <template v-if="summary">
          <div
            v-for="a in summary.achievements"
            :key="a.code"
            class="glass flex flex-col items-center p-4 text-center"
            :class="a.unlocked ? 'trophy-on' : 'opacity-50 grayscale'"
          >
            <span class="text-4xl" aria-hidden="true">{{ a.unlocked ? '🏆' : '🔒' }}</span>
            <p class="mt-2 font-semibold">{{ t(`achievements.${a.code}.name`) }}</p>
            <p class="mt-1 text-xs text-white/70">{{ t(`achievements.${a.code}.desc`) }}</p>
            <p class="mt-2 text-[11px]" :class="a.unlocked ? 'text-emerald-300' : 'text-white/50'">
              {{ a.unlocked && a.awarded_at ? t('profile.unlocked_on', { date: new Date(a.awarded_at).toLocaleDateString(locale) }) : t('profile.locked') }}
            </p>
          </div>
        </template>
        <template v-else-if="!error"><div v-for="n in 9" :key="n" class="skeleton h-36" /></template>
      </div>
    </section>

    <section class="glass p-5">
      <div class="mb-3 flex items-center justify-between">
        <h2 class="font-display text-lg font-bold">{{ t('lobby.recent') }}</h2>
        <NuxtLink to="/history" class="text-sm text-sky-300 hover:underline">{{ t('lobby.view_all') }}</NuxtLink>
      </div>
      <ul v-if="summary?.recent_games.length" class="space-y-2">
        <li v-for="g in summary.recent_games" :key="g.id" class="flex items-center gap-3 rounded-xl bg-white/5 px-3 py-2 text-sm">
          <GameResultBadge :status="g.status" />
          <span class="flex-1">{{ g.category }} · <span class="font-mono">{{ g.secret_word }}</span></span>
          <span>{{ g.score ?? 0 }}</span>
        </li>
      </ul>
      <p v-else-if="summary" class="text-sm text-white/60">{{ t('lobby.no_games') }}</p>
    </section>
  </div>
</template>

<style scoped>
.trophy-on {
  border-color: rgba(255, 211, 77, 0.55);
  box-shadow: 0 0 22px rgba(255, 211, 77, 0.25);
}
</style>
