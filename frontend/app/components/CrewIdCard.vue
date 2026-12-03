<script setup lang="ts">
import { useAuthStore } from '~/stores/auth'
import { useToastStore } from '~/stores/toast'

const props = defineProps<{ flash?: number }>()
const auth = useAuthStore()
const toast = useToastStore()
const { t } = useI18n()
const card = ref<HTMLElement | null>(null)
const flashing = ref(false)

watch(
  () => props.flash,
  () => {
    flashing.value = true
    setTimeout(() => (flashing.value = false), 700)
  },
)

function tilt(e: PointerEvent) {
  const el = card.value
  if (!el || document.documentElement.classList.contains('reduce-motion')) return
  const r = el.getBoundingClientRect()
  const x = (e.clientX - r.left) / r.width
  const y = (e.clientY - r.top) / r.height
  el.style.transform = `perspective(900px) rotateY(${(x - 0.5) * 14}deg) rotateX(${(0.5 - y) * 14}deg)`
  el.style.setProperty('--shine-x', `${x * 100}%`)
  el.style.setProperty('--shine-y', `${y * 100}%`)
}
function reset() {
  if (card.value) card.value.style.transform = ''
}
async function copyId() {
  if (!auth.user) return
  try {
    await navigator.clipboard.writeText(auth.user.player_id)
    toast.success(t('settings.copied'))
  } catch {
    toast.error(t('errors.generic'))
  }
}
</script>

<template>
  <div
    ref="card"
    class="crew-card relative overflow-hidden rounded-3xl border border-white/20 p-5 transition-transform duration-150"
    :class="{ flash: flashing }"
    @pointermove="tilt"
    @pointerleave="reset"
  >
    <div class="shine" aria-hidden="true" />
    <div class="relative flex items-center gap-4">
      <div class="rounded-2xl bg-black/30 p-2"><CharacterSvg :character="auth.character" :size="72" /></div>
      <div class="min-w-0 flex-1">
        <p class="text-xs uppercase tracking-[0.3em] text-white/60">{{ t('settings.crew_id') }}</p>
        <p class="truncate font-display text-xl font-bold">{{ auth.displayName }}</p>
        <div class="mt-1 flex items-center gap-2 text-sm">
          <FlagIcon :code="auth.country" />
          <template v-if="auth.user">
            <span class="font-mono tracking-wider" :title="t('settings.permanent')">🔒 {{ auth.user.player_id }}</span>
            <button class="rounded-md bg-white/10 px-2 py-0.5 text-xs hover:bg-white/20" @click="copyId">{{ t('settings.copy') }}</button>
          </template>
          <span v-else class="text-white/60">{{ t('guest.no_id') }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.crew-card {
  background: linear-gradient(135deg, rgba(124, 58, 237, 0.45), rgba(61, 214, 255, 0.25) 60%, rgba(255, 61, 110, 0.25));
  box-shadow: 0 0 30px rgba(177, 92, 255, 0.35);
  --shine-x: 50%;
  --shine-y: 50%;
}
.shine {
  position: absolute;
  inset: 0;
  background: radial-gradient(circle at var(--shine-x) var(--shine-y), rgba(255, 255, 255, 0.28), transparent 45%);
  pointer-events: none;
}
.flash {
  animation: green-flash 0.7s ease;
}
@keyframes green-flash {
  0% { box-shadow: 0 0 0 rgba(57, 255, 159, 0); }
  40% { box-shadow: 0 0 45px rgba(57, 255, 159, 0.95); }
  100% { box-shadow: 0 0 30px rgba(177, 92, 255, 0.35); }
}
</style>
