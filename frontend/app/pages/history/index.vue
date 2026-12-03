<script setup lang="ts">
import type { GameSummary } from '~/types/api'
import { useAuthStore } from '~/stores/auth'

definePageMeta({ access: 'player' })

interface Page {
  items: GameSummary[]
  total: number
  page: number
  page_size: number
}

const { t, locale } = useI18n()
useHead({ title: () => t('history.title') })
const auth = useAuthStore()
const api = useApi()
const errorText = useErrorText()

const filters = ['all', 'won', 'lost', 'abandoned'] as const
const status = ref<(typeof filters)[number]>('all')
const sort = ref<'date' | 'score'>('date')
const page = ref(1)
const data = ref<Page | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)
const pages = computed(() => (data.value ? Math.max(1, Math.ceil(data.value.total / data.value.page_size)) : 1))

async function load() {
  loading.value = true
  error.value = null
  try {
    data.value = await api.get<Page>('/games', { status: status.value, sort: sort.value, page: page.value, page_size: 20 })
  } catch (err) {
    error.value = errorText(err)
  } finally {
    loading.value = false
  }
}
watch([status, sort], () => {
  page.value = 1
  void load()
})
watch(page, load)
onMounted(load)

function when(iso: string | null) {
  return iso ? new Date(iso).toLocaleString(locale.value === 'ms' ? 'ms-MY' : 'en-GB', { dateStyle: 'medium', timeStyle: 'short' }) : '—'
}
</script>

<template>
  <div class="space-y-6">
    <header class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 class="font-display text-3xl font-bold neon-text">{{ t('history.title') }}</h1>
        <p v-if="auth.isGuest" class="mt-1 text-sm text-amber-200">{{ t('history.guest_note') }}</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <div class="flex rounded-full bg-white/5 p-1" role="group" :aria-label="t('history.filter')">
          <button
            v-for="f in filters"
            :key="f"
            class="rounded-full px-3 py-1 text-sm"
            :class="status === f ? 'bg-fuchsia-500/40 text-white' : 'text-white/70 hover:text-white'"
            :aria-pressed="status === f"
            @click="status = f"
          >
            {{ f === 'all' ? t('history.all') : t(`status.${f}`) }}
          </button>
        </div>
        <label class="sr-only" for="sort">{{ t('history.sort') }}</label>
        <select id="sort" v-model="sort" class="rounded-full border border-white/20 bg-black/40 px-3 py-1.5 text-sm">
          <option value="date">{{ t('history.sort_date') }}</option>
          <option value="score">{{ t('history.sort_score') }}</option>
        </select>
      </div>
    </header>

    <div v-if="error" class="glass flex items-center justify-between p-4" role="alert">
      <span>{{ error }}</span>
      <button class="btn btn-ghost btn-sm" @click="load">{{ t('common.retry') }}</button>
    </div>

    <div v-else-if="loading && !data" class="space-y-2"><div v-for="n in 6" :key="n" class="skeleton h-14" /></div>

    <div v-else-if="data && !data.items.length" class="glass p-10 text-center">
      <CharacterSvg character="green_phantom" pose="wave" :size="90" class="mx-auto" />
      <p class="mt-4 text-white/70">{{ t('history.empty') }}</p>
      <NuxtLink to="/lobby" class="btn btn-primary mt-4">{{ t('lobby.launch') }}</NuxtLink>
    </div>

    <template v-else-if="data">
      <div class="glass hidden overflow-x-auto md:block">
        <table class="w-full text-left text-sm">
          <thead class="text-xs uppercase tracking-wider text-white/60">
            <tr>
              <th class="p-3">{{ t('history.date') }}</th>
              <th class="p-3">{{ t('arena.category') }}</th>
              <th class="p-3">{{ t('history.result') }}</th>
              <th class="p-3">{{ t('history.word') }}</th>
              <th class="p-3">{{ t('arena.lives_left') }}</th>
              <th class="p-3">{{ t('history.wrong') }}</th>
              <th class="p-3">{{ t('history.help') }}</th>
              <th class="p-3">{{ t('arena.score') }}</th>
              <th class="p-3">{{ t('history.character') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="g in data.items" :key="g.id" class="border-t border-white/5 transition hover:bg-white/5">
              <td class="p-3"><NuxtLink :to="`/history/${g.id}`" class="text-sky-300 hover:underline">{{ when(g.started_at) }}</NuxtLink></td>
              <td class="p-3">{{ g.category }}</td>
              <td class="p-3"><GameResultBadge :status="g.status" /></td>
              <td class="p-3 font-mono">{{ g.secret_word ?? '•••' }}</td>
              <td class="p-3">{{ g.lives }}/{{ g.max_lives }}</td>
              <td class="p-3">{{ g.wrong_guesses }}</td>
              <td class="p-3">{{ [g.scan_used ? '📡' : '', g.hint_used ? '💡' : ''].join(' ').trim() || '—' }}</td>
              <td class="p-3 font-semibold">{{ g.score ?? 0 }}</td>
              <td class="p-3"><CharacterSvg :character="g.selected_character" :size="26" :blink="false" /></td>
            </tr>
          </tbody>
        </table>
      </div>

      <ul class="space-y-3 md:hidden">
        <li v-for="g in data.items" :key="g.id">
          <NuxtLink :to="`/history/${g.id}`" class="glass flex items-center gap-3 p-4">
            <CharacterSvg :character="g.selected_character" :size="36" :blink="false" />
            <div class="min-w-0 flex-1">
              <p class="flex items-center gap-2"><GameResultBadge :status="g.status" /> <span class="font-mono">{{ g.secret_word ?? '•••' }}</span></p>
              <p class="mt-1 text-xs text-white/60">{{ when(g.started_at) }} · {{ g.category }} · ❤ {{ g.lives }} · ✖ {{ g.wrong_guesses }}</p>
            </div>
            <span class="font-display font-bold">{{ g.score ?? 0 }}</span>
          </NuxtLink>
        </li>
      </ul>

      <nav class="flex items-center justify-center gap-3" :aria-label="t('history.pages')">
        <button class="btn btn-ghost btn-sm" :disabled="page <= 1 || loading" @click="page--">← {{ t('history.prev') }}</button>
        <span class="text-sm text-white/70">{{ t('history.page_of', { page, pages }) }}</span>
        <button class="btn btn-ghost btn-sm" :disabled="page >= pages || loading" @click="page++">{{ t('history.next') }} →</button>
      </nav>
    </template>
  </div>
</template>
