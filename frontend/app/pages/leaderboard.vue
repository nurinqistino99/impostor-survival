<script setup lang="ts">
import type { LeaderboardResponse, LeaderboardRow } from '~/types/api'
import { useAuthStore } from '~/stores/auth'

definePageMeta({ access: 'public' })

const { t } = useI18n()
useHead({ title: () => t('leaderboard.title') })
const auth = useAuthStore()
const api = useApi()
const errorText = useErrorText()

const query = ref('')
const appliedQuery = ref('')
const page = ref(1)
const data = ref<LeaderboardResponse | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)
let debounce: ReturnType<typeof setTimeout> | undefined

async function load() {
  loading.value = true
  error.value = null
  try {
    data.value = await api.get<LeaderboardResponse>('/leaderboard', {
      page: page.value,
      page_size: 20,
      q: appliedQuery.value || undefined,
    })
  } catch (err) {
    error.value = errorText(err)
  } finally {
    loading.value = false
  }
}
onMounted(load)
watch(page, load)
watch(query, (v) => {
  clearTimeout(debounce)
  debounce = setTimeout(() => {
    appliedQuery.value = v.trim()
    if (page.value !== 1) page.value = 1
    else void load()
  }, 350)
})

const showPodium = computed(() => page.value === 1 && !appliedQuery.value)
const podium = computed<(LeaderboardRow | null)[]>(() => {
  const p = data.value?.podium ?? []
  return [p[1] ?? null, p[0] ?? null, p[2] ?? null]
})
const listRows = computed(() => (data.value?.items ?? []).filter((r) => !showPodium.value || r.rank > 3))
const pages = computed(() => (data.value ? Math.max(1, Math.ceil(data.value.total / data.value.page_size)) : 1))
const meOnPage = computed(() => (data.value?.items ?? []).some((r) => r.is_me))
const showMyBar = computed(() => !!data.value?.my_rank && !meOnPage.value)
</script>

<template>
  <div class="space-y-8 pb-20">
    <header class="text-center">
      <h1 class="font-display text-3xl font-black tracking-wider neon-text sm:text-4xl">{{ t('leaderboard.title') }}</h1>
      <p class="mt-2 text-white/70">{{ t('leaderboard.subtitle') }}</p>
    </header>

    <div class="mx-auto max-w-md">
      <label for="lb-search" class="sr-only">{{ t('leaderboard.search_label') }}</label>
      <input id="lb-search" v-model="query" type="search" class="neon-input" :placeholder="t('leaderboard.search_placeholder')" autocomplete="off" />
    </div>

    <div v-if="error" class="glass mx-auto flex max-w-xl items-center justify-between p-4" role="alert">
      <span>{{ error }}</span>
      <button class="btn btn-ghost btn-sm" @click="load">{{ t('common.retry') }}</button>
    </div>

    <template v-else-if="!data && loading">
      <div class="flex items-end justify-center gap-4"><div class="skeleton h-40 w-1/4" /><div class="skeleton h-52 w-1/4" /><div class="skeleton h-32 w-1/4" /></div>
      <div class="space-y-2"><div v-for="n in 6" :key="n" class="skeleton h-16" /></div>
    </template>

    <template v-else-if="data">
      <div v-if="!data.total" class="glass p-10 text-center">
        <CharacterSvg character="yellow_explorer" pose="wave" :size="100" class="mx-auto" />
        <p class="mt-4 font-display text-xl">{{ appliedQuery ? t('leaderboard.no_match') : t('leaderboard.empty') }}</p>
        <NuxtLink v-if="!appliedQuery" to="/lobby" class="btn btn-primary mt-5">{{ t('lobby.launch') }}</NuxtLink>
      </div>

      <template v-else>
        <section v-if="showPodium" class="flex items-end justify-center gap-2 sm:gap-6" :aria-label="t('leaderboard.podium')">
          <PodiumCard :row="podium[0]" :place="2" :delay="0.4" />
          <PodiumCard :row="podium[1]" :place="1" :delay="0.8" />
          <PodiumCard :row="podium[2]" :place="3" :delay="0" />
        </section>

        <section :aria-label="t('leaderboard.ranked')">
          <div class="hidden grid-cols-[4rem_1fr_5rem_5rem_6rem_7rem] gap-3 px-4 pb-2 text-xs uppercase tracking-wider text-white/50 md:grid">
            <span>{{ t('leaderboard.rank') }}</span><span>{{ t('leaderboard.player') }}</span><span>{{ t('stats.wins') }}</span>
            <span>{{ t('stats.games') }}</span><span>{{ t('stats.win_rate') }}</span><span class="text-right">{{ t('arena.score') }}</span>
          </div>
          <ol class="space-y-2">
            <li
              v-for="(r, i) in listRows"
              :key="r.player_id"
              class="row glass grid grid-cols-[3rem_1fr_auto] items-center gap-3 px-4 py-3 md:grid-cols-[4rem_1fr_5rem_5rem_6rem_7rem]"
              :class="{ me: r.is_me }"
              :style="{ animationDelay: `${Math.min(i, 12) * 0.04}s` }"
            >
              <span class="font-display text-2xl font-black text-white/80">#{{ r.rank }}</span>
              <div class="flex min-w-0 items-center gap-3">
                <CharacterSvg :character="r.selected_character" :size="38" :blink="false" />
                <div class="min-w-0">
                  <p class="flex items-center gap-2 truncate font-semibold">
                    <FlagIcon :code="r.country_code" size="0.9rem" />
                    <span class="truncate">{{ r.username }}</span>
                    <span v-if="r.is_me" class="rounded-full bg-fuchsia-500 px-2 text-[10px] font-black text-white">{{ t('leaderboard.you') }}</span>
                  </p>
                  <p class="font-mono text-[11px] text-white/50">{{ r.player_id }}</p>
                  <p class="text-xs text-white/60 md:hidden">{{ r.total_wins }}/{{ r.total_games }} · {{ r.win_rate }}%</p>
                </div>
              </div>
              <span class="hidden md:block">{{ r.total_wins }}</span>
              <span class="hidden md:block">{{ r.total_games }}</span>
              <span class="hidden md:block">{{ r.win_rate }}%</span>
              <span class="text-right font-display text-lg font-bold">{{ r.total_score.toLocaleString() }}</span>
            </li>
          </ol>
          <p v-if="showPodium && !listRows.length" class="mt-4 text-center text-sm text-white/50">{{ t('leaderboard.only_podium') }}</p>
        </section>

        <nav v-if="pages > 1" class="flex items-center justify-center gap-3" :aria-label="t('history.pages')">
          <button class="btn btn-ghost btn-sm" :disabled="page <= 1 || loading" @click="page--">← {{ t('history.prev') }}</button>
          <span class="text-sm text-white/70">{{ t('history.page_of', { page, pages }) }}</span>
          <button class="btn btn-ghost btn-sm" :disabled="page >= pages || loading" @click="page++">{{ t('history.next') }} →</button>
        </nav>
      </template>
    </template>

    <div v-if="showMyBar && data?.my_rank" class="fixed inset-x-0 bottom-0 z-40 border-t border-fuchsia-400/50 bg-[#0a0718]/95 px-4 py-3 backdrop-blur" role="status">
      <div class="mx-auto flex max-w-6xl items-center gap-3 text-sm">
        <CharacterSvg :character="auth.character" :size="28" :blink="false" />
        <span class="font-semibold">{{ t('leaderboard.your_rank', { rank: data.my_rank.rank }) }}</span>
        <span class="ml-auto font-display font-bold">{{ data.my_rank.total_score.toLocaleString() }} {{ t('common.points') }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.row {
  border-radius: 1rem;
  opacity: 0;
  animation: slide-in 0.45s ease forwards;
  transition: box-shadow 0.2s, border-color 0.2s;
}
.row:hover {
  box-shadow: 0 0 22px rgba(177, 92, 255, 0.5);
}
.row.me {
  border-color: #ff5cf4;
  box-shadow: 0 0 0 1px #ff5cf4, 0 0 26px rgba(255, 92, 244, 0.55);
}
@keyframes slide-in {
  from { opacity: 0; transform: translateX(-24px); }
  to { opacity: 1; transform: none; }
}
</style>