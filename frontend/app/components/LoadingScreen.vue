<script setup lang="ts">
import { taglineFor } from '~/utils/constants'

const { locale, t } = useI18n()
</script>

<template>
  <div class="fixed inset-0 z-[90] flex flex-col items-center justify-center gap-6 bg-[#05030d]" role="status" aria-live="polite">
    <div class="relative flex h-44 w-44 items-center justify-center">
      <div class="ring absolute inset-0 rounded-full" />
      <div class="anim-float"><CharacterSvg character="purple_phantom" :size="90" /></div>
    </div>
    <p class="font-display text-lg neon-text">{{ taglineFor(locale) }}</p>
    <span class="sr-only">{{ t('common.loading') }}</span>
  </div>
</template>

<style scoped>
.ring {
  border: 3px solid transparent;
  border-top-color: #b15cff;
  border-right-color: #3dd6ff;
  animation: spin 1.1s linear infinite;
  box-shadow: 0 0 30px rgba(177, 92, 255, 0.35);
}
</style>
