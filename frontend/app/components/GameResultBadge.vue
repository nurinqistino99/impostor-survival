<script setup lang="ts">
import type { GameStatus } from '~/types/api'

defineProps<{ status: GameStatus }>()
const { t } = useI18n()
const styles: Record<GameStatus, string> = {
  won: 'border-emerald-400/60 bg-emerald-500/15 text-emerald-200',
  lost: 'border-rose-400/60 bg-rose-500/15 text-rose-200',
  abandoned: 'border-slate-400/60 bg-slate-500/15 text-slate-200',
  in_progress: 'border-sky-400/60 bg-sky-500/15 text-sky-200',
}
const icons: Record<GameStatus, string> = { won: '✔', lost: '✖', abandoned: '⏏', in_progress: '▶' }
</script>

<template>
  <span class="inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-semibold" :class="styles[status]">
    <span aria-hidden="true">{{ icons[status] }}</span>{{ t(`status.${status}`) }}
  </span>
</template>
