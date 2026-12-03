<script setup lang="ts">
import type { GameView } from '~/types/api'
import { ApiError } from '~/utils/apiError'

definePageMeta({ access: 'player' })

const { t } = useI18n()
useHead({ title: () => t('history.detail_title') })
const route = useRoute()
const api = useApi()
const errorText = useErrorText()
const game = ref<GameView | null>(null)
const state = ref<'loading' | 'ready' | 'missing' | 'error'>('loading')
const error = ref<string | null>(null)

async function load() {
  state.value = 'loading'
  try {
    game.value = (await api.get<{ game: GameView }>(`/games/${String(route.params.id)}`)).game
    state.value = 'ready'
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) state.value = 'missing'
    else {
      error.value = errorText(err)
      state.value = 'error'
    }
  }
}
onMounted(load)

const finalPattern = computed(() => {
  const g = game.value
  if (!g) return []
  return g.status === 'won' && g.secret_word ? g.secret_word.split('') : g.pattern
})
</script>

<template>
  <div class="space-y-6">
    <NuxtLink to="/history" class="text-sm text-sky-300 hover:underline">← {{ t('history.title') }}</NuxtLink>
    <div v-if="state === 'loading'" class="space-y-3"><div class="skeleton h-24" /><div class="skeleton h-64" /></div>
    <div v-else-if="state === 'missing'" class="glass p-8 text-center">{{ t('arena.missing_title') }}</div>
    <div v-else-if="state === 'error'" class="glass flex items-center justify-between p-4" role="alert">
      <span>{{ error }}</span><button class="btn btn-ghost btn-sm" @click="load">{{ t('common.retry') }}</button>
    </div>
    <template v-else-if="game">
      <header class="glass flex flex-wrap items-center gap-4 p-5">
        <CharacterSvg :character="game.selected_character" :size="56" />
        <div class="flex-1">
          <h1 class="font-display text-2xl font-bold">{{ game.category }} <GameResultBadge :status="game.status" /></h1>
          <p class="text-sm text-white/70">
            {{ t('arena.lives_left') }}: {{ game.lives }} · {{ t('history.wrong') }}: {{ game.wrong_guesses }} · {{ t('arena.score') }}: {{ game.score ?? '—' }}
          </p>
        </div>
        <NuxtLink v-if="game.status === 'in_progress'" :to="`/game/${game.id}`" class="btn btn-primary">▶ {{ t('lobby.resume') }}</NuxtLink>
      </header>

      <section class="glass p-6">
        <h2 class="mb-4 text-xs font-semibold uppercase tracking-widest text-white/60">{{ t('history.final_board') }}</h2>
        <ArenaWordBoard :pattern="finalPattern" :reveal="game.status === 'lost' || game.status === 'abandoned' ? game.secret_word : null" />
        <p v-if="game.status === 'in_progress'" class="mt-4 text-center text-sm text-white/60">{{ t('history.secret_hidden') }}</p>
      </section>

      <section class="glass p-6">
        <h2 class="mb-4 text-xs font-semibold uppercase tracking-widest text-white/60">{{ t('history.moves') }}</h2>
        <ol class="space-y-2">
          <li v-for="m in game.moves ?? []" :key="m.move_number" class="flex items-start gap-3 rounded-xl bg-white/5 px-3 py-2 text-sm">
            <span class="w-8 font-mono text-white/50">#{{ m.move_number }}</span>
            <ArenaMoveLog :moves="[m]" class="flex-1 [&_h3]:hidden" />
          </li>
          <li v-if="!game.moves?.length" class="text-white/60">{{ t('arena.no_moves') }}</li>
        </ol>
      </section>
    </template>
  </div>
</template>
