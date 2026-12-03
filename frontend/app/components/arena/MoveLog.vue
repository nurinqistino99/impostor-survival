<script setup lang="ts">
import type { GameMove } from '~/types/api'

const props = defineProps<{ moves: GameMove[] }>()
const { t } = useI18n()

function describe(m: GameMove): { icon: string; text: string; tone: string } {
  const r = m.result as Record<string, unknown>
  switch (m.action) {
    case 'letter':
      return r.correct
        ? { icon: '✔', text: t('log.letter_ok', { letter: m.input, n: (r.positions as number[] | undefined)?.length ?? 0 }), tone: 'text-emerald-300' }
        : { icon: '⚡', text: t('log.letter_bad', { letter: m.input }), tone: 'text-rose-300' }
    case 'word':
      return r.correct
        ? { icon: '🏁', text: t('log.word_ok', { word: m.input }), tone: 'text-emerald-300' }
        : { icon: '⚡', text: t('log.word_bad', { word: m.input }), tone: 'text-rose-300' }
    case 'scan':
      return { icon: '📡', text: t('log.scan', { letter: m.input, n: Number(r.count ?? 0) }), tone: 'text-sky-300' }
    case 'hint':
      return { icon: '💡', text: t('log.hint', { cost: Number(r.life_cost ?? 0) }), tone: 'text-amber-200' }
    case 'sabotage':
      return { icon: '🚨', text: t('log.sabotage', { letter: String(r.locked_letter ?? m.input) }), tone: 'text-rose-400' }
    case 'abandon':
      return { icon: '⏏', text: t('log.abandon'), tone: 'text-slate-300' }
    case 'timeout':
      return { icon: '⏱', text: t('log.timeout'), tone: 'text-rose-400' }
    default:
      return { icon: '•', text: m.action, tone: '' }
  }
}

const items = computed(() => [...props.moves].reverse().map((m) => ({ key: m.move_number, ...describe(m) })))
</script>

<template>
  <div>
    <h3 class="mb-2 text-xs font-semibold uppercase tracking-widest text-white/60">{{ t('arena.move_log') }}</h3>
    <ol class="max-h-48 space-y-1 overflow-y-auto pr-1 text-sm" aria-live="polite">
      <li v-if="!items.length" class="text-white/50">{{ t('arena.no_moves') }}</li>
      <li v-for="item in items" :key="item.key" class="flex gap-2" :class="item.tone">
        <span aria-hidden="true">{{ item.icon }}</span><span>{{ item.text }}</span>
      </li>
    </ol>
  </div>
</template>