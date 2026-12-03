<script setup lang="ts">
import { useToastStore } from '~/stores/toast'

const toasts = useToastStore()
const { t } = useI18n()
</script>

<template>
  <div class="pointer-events-none fixed bottom-4 right-4 z-[100] flex w-[min(92vw,360px)] flex-col gap-2" aria-live="polite" role="status">
    <TransitionGroup name="toast">
      <div
        v-for="item in toasts.items"
        :key="item.id"
        class="pointer-events-auto flex items-start gap-3 rounded-2xl border px-4 py-3 text-sm backdrop-blur-md"
        :class="{
          'border-emerald-400/60 bg-emerald-500/15 shadow-[0_0_20px_rgba(57,255,159,0.35)]': item.kind === 'success',
          'border-rose-400/60 bg-rose-500/15 shadow-[0_0_20px_rgba(255,61,110,0.35)]': item.kind === 'error',
          'border-sky-400/60 bg-sky-500/15 shadow-[0_0_20px_rgba(61,214,255,0.35)]': item.kind === 'info',
        }"
      >
        <span aria-hidden="true">{{ item.kind === 'success' ? '✔' : item.kind === 'error' ? '⚠' : 'ℹ' }}</span>
        <p class="flex-1">{{ item.text }}</p>
        <button class="opacity-70 hover:opacity-100" :aria-label="t('common.close')" @click="toasts.dismiss(item.id)">✕</button>
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.toast-enter-active {
  animation: toast-in 0.45s cubic-bezier(0.34, 1.56, 0.64, 1);
}
.toast-leave-active {
  transition: opacity 0.25s, transform 0.25s;
}
.toast-leave-to {
  opacity: 0;
  transform: translateX(40px);
}
@keyframes toast-in {
  from { opacity: 0; transform: translateX(60px) scale(0.9); }
  to { opacity: 1; transform: none; }
}
</style>
