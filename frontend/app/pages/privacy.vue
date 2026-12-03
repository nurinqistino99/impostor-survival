<script setup lang="ts">
definePageMeta({ access: 'public' })
const { t } = useI18n()
useHead({ title: () => t('footer.privacy') })
</script>

<template>
  <article class="glass mx-auto max-w-3xl space-y-4 p-8">
    <h1 class="font-display text-2xl font-bold neon-text">{{ t('legal.privacy_title') }}</h1>
    <p v-for="n in 5" :key="n" class="text-white/80">{{ t(`legal.privacy_${n}`) }}</p>
  </article>
</template>
