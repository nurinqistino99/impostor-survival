<script setup lang="ts">
import { taglineFor } from '~/utils/constants'

const { locale, t } = useI18n()
const { mood, airlock, shake } = useMascot()
const panel = ref<HTMLElement | null>(null)
const alert = useState<string | null>('auth-alert', () => null)

watch(shake, () => {
  const el = panel.value
  if (!el) return
  el.classList.remove('anim-shake')
  void el.offsetWidth
  el.classList.add('anim-shake')
})

const pose = computed(() => (mood.value === 'cover' ? 'cover' : mood.value === 'hit' ? 'hit' : mood.value === 'happy' ? 'happy' : 'idle'))
</script>

<template>
  <div class="relative flex min-h-screen flex-col items-center justify-center overflow-hidden px-4 py-10">
    <div class="corridor" aria-hidden="true" />
    <div class="absolute right-4 top-4"><LanguageSwitcher /></div>

    <NuxtLink to="/" class="mb-2 font-display text-2xl font-black tracking-[0.25em] neon-text sm:text-3xl">IMPOSTOR SURVIVAL</NuxtLink>
    <p class="mb-8 text-sm text-white/70">{{ taglineFor(locale) }}</p>

    <div class="relative w-full max-w-md">
      <div class="peek" :class="`mood-${mood}`" aria-hidden="true">
        <CharacterSvg character="red_shadow" :pose="pose" :size="86" />
        <span v-if="mood === 'hit'" class="zap" />
      </div>

      <div ref="panel" class="glass terminal relative overflow-hidden p-6 sm:p-8">
        <div class="scanlines" aria-hidden="true" />
        <div v-if="alert" class="relative mb-4 rounded-lg border border-rose-400/60 bg-rose-500/20 px-3 py-2 text-sm text-rose-100" role="alert" aria-live="assertive">
          ⚠ {{ alert }}
        </div>
        <div class="relative">
          <slot />
        </div>
      </div>
    </div>

    <div class="airlock" :class="{ open: airlock }" aria-hidden="true">
      <div class="door left" />
      <div class="door right" />
    </div>
    <span class="sr-only" aria-live="polite">{{ airlock ? t('auth.boarding') : '' }}</span>
  </div>
</template>

<style scoped>
.corridor {
  position: absolute;
  inset: 0;
  z-index: -5;
  background:
    linear-gradient(90deg, transparent 0 18%, rgba(61, 214, 255, 0.12) 18.5%, transparent 19.5% 80.5%, rgba(177, 92, 255, 0.12) 81%, transparent 82%),
    repeating-linear-gradient(0deg, rgba(255, 255, 255, 0.02) 0 2px, transparent 2px 90px),
    radial-gradient(60% 50% at 50% 50%, rgba(28, 21, 64, 0.8), transparent 80%);
  filter: blur(2px);
}
.terminal {
  border-color: rgba(61, 214, 255, 0.45);
  box-shadow: 0 0 40px rgba(177, 92, 255, 0.35), 0 0 2px rgba(61, 214, 255, 0.8) inset;
}
.scanlines {
  position: absolute;
  inset: 0;
  background: repeating-linear-gradient(0deg, rgba(255, 255, 255, 0.035) 0 1px, transparent 1px 3px);
  pointer-events: none;
}
.peek {
  position: absolute;
  top: -58px;
  right: 18px;
  z-index: 2;
  animation: peek 4s ease-in-out infinite;
}
@keyframes peek {
  0%, 100% { transform: translateY(6px) rotate(4deg); }
  50% { transform: translateY(0) rotate(-3deg); }
}
.peek.mood-cover {
  animation: none;
  transform: translateY(10px);
}
.zap {
  position: absolute;
  top: 40%;
  right: 100%;
  width: 160px;
  height: 3px;
  background: linear-gradient(90deg, transparent, #ff3d6e, #fff);
  box-shadow: 0 0 12px #ff3d6e;
  animation: zap 0.35s ease-out forwards;
}
@keyframes zap {
  from { transform: translateX(-120px); opacity: 1; }
  to { transform: translateX(0); opacity: 0; }
}
.airlock {
  pointer-events: none;
  position: fixed;
  inset: 0;
  z-index: 70;
  display: flex;
}
.door {
  flex: 1;
  background: repeating-linear-gradient(90deg, #1c1540 0 30px, #120d28 30px 60px);
  border: 2px solid rgba(61, 214, 255, 0.5);
  transform: scaleX(0);
  transition: transform 0.45s ease;
}
.door.left { transform-origin: left; }
.door.right { transform-origin: right; }
.airlock.open .door {
  transform: scaleX(1);
}
</style>
