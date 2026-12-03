<script setup lang="ts">
import { passwordStrength } from '~/utils/validation'

const props = defineProps<{ password: string }>()
const { t } = useI18n()
const score = computed(() => passwordStrength(props.password))
const colors = ['#ff3d6e', '#ff8a3d', '#ffd34d', '#7dff6a', '#39ff9f']
</script>

<template>
  <div class="mt-2" aria-live="polite">
    <div class="flex gap-1" aria-hidden="true">
      <span
        v-for="i in 4"
        :key="i"
        class="h-2 flex-1 rounded-full transition-all duration-300"
        :style="{
          background: i <= score ? colors[score] : 'rgba(255,255,255,0.08)',
          boxShadow: i <= score ? `0 0 10px ${colors[score]}` : 'none',
        }"
      />
    </div>
    <p class="mt-1 text-xs" :style="{ color: colors[score] }">
      {{ t('auth.reactor') }}: {{ t(`auth.strength.${score}`) }}
    </p>
  </div>
</template>
