<script setup lang="ts">
import type { NuxtError } from '#app'

const props = defineProps<{ error: NuxtError }>()
const { t } = useI18n()
const status = computed(() => props.error?.statusCode ?? 500)
const kind = computed(() => (status.value === 404 ? '404' : status.value === 403 ? '403' : status.value === 429 ? '429' : '500'))
const retryAfter = computed(() => {
  const data = props.error?.data as { retryAfter?: number } | string | undefined
  return typeof data === 'object' && data?.retryAfter ? Number(data.retryAfter) : 30
})
const countdown = ref(retryAfter.value)
let timer: ReturnType<typeof setInterval> | undefined
onMounted(() => {
  if (kind.value === '429') timer = setInterval(() => (countdown.value = Math.max(0, countdown.value - 1)), 1000)
})
onBeforeUnmount(() => clearInterval(timer))
useHead({ title: () => t(`errorpage.title_${kind.value}`) })

function home() {
  clearError({ redirect: '/' })
}
function retry() {
  clearError()
  window.location.reload()
}
</script>

<template>
  <div class="relative flex min-h-screen flex-col items-center justify-center gap-6 px-4 text-center">
    <StarField />
    <div class="drift relative">
      <CharacterSvg :character="kind === '404' ? 'purple_phantom' : kind === '403' ? 'black_agent' : kind === '429' ? 'yellow_explorer' : 'red_shadow'" :pose="kind === '500' ? 'hit' : 'cover'" :size="130" />
      <svg v-if="kind === '404'" class="tether" viewBox="0 0 120 60" width="120" height="60" aria-hidden="true">
        <path d="M0 50 Q30 10 55 35 M65 25 Q90 0 120 20" stroke="#3dd6ff" stroke-width="3" fill="none" stroke-dasharray="6 4" />
      </svg>
    </div>
    <p class="font-display text-6xl font-black neon-text">{{ status }}</p>
    <h1 class="font-display text-2xl font-bold">{{ t(`errorpage.title_${kind}`) }}</h1>
    <p class="max-w-md text-white/70">{{ t(`errorpage.body_${kind}`) }}</p>
    <p v-if="kind === '429'" class="font-display text-xl text-amber-200" aria-live="polite">{{ t('errorpage.wait', { seconds: countdown }) }}</p>
    <div class="flex flex-wrap justify-center gap-3">
      <button class="btn btn-primary" @click="home">🏠 {{ t('errorpage.home') }}</button>
      <button v-if="kind !== '404'" class="btn btn-ghost" :disabled="kind === '429' && countdown > 0" @click="retry">{{ t('common.retry') }}</button>
    </div>
  </div>
</template>

<style scoped>
.drift {
  animation: drift 6s ease-in-out infinite;
}
@keyframes drift {
  0%, 100% { transform: translate(0, 0) rotate(-6deg); }
  50% { transform: translate(16px, -14px) rotate(8deg); }
}
.tether {
  position: absolute;
  left: -110px;
  top: 40%;
}
</style>