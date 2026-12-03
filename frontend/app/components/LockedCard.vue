<script setup lang="ts">
const { t } = useI18n()
</script>

<template>
  <div class="flex flex-col items-center gap-3 rounded-2xl border border-white/10 bg-white/5 p-8 text-center">
    <span class="text-4xl" aria-hidden="true">🔒</span>
    <p class="font-semibold">{{ t('guest.unlock_title') }}</p>
    <p class="text-sm text-white/70">{{ t('guest.save_progress') }}</p>
    <NuxtLink to="/register" class="btn btn-primary">{{ t('nav.create_account') }}</NuxtLink>
  </div>
</template>
