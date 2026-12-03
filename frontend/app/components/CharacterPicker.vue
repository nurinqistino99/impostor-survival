<script setup lang="ts">
import { CHARACTER_IDS } from '~/utils/constants'
import { characterStyle } from '~/utils/characters'

const model = defineModel<string>({ default: 'red_shadow' })
const { t } = useI18n()
const spinning = ref<string | null>(null)

function choose(id: string) {
  if (id === model.value) return
  model.value = id
  spinning.value = id
  setTimeout(() => (spinning.value = null), 650)
}

function tilt(e: PointerEvent) {
  const el = e.currentTarget as HTMLElement
  const r = el.getBoundingClientRect()
  const x = (e.clientX - r.left) / r.width - 0.5
  const y = (e.clientY - r.top) / r.height - 0.5
  el.style.transform = `perspective(700px) rotateY(${x * 16}deg) rotateX(${-y * 16}deg)`
}
function untilt(e: PointerEvent) {
  ;(e.currentTarget as HTMLElement).style.transform = ''
}
</script>

<template>
  <div class="grid grid-cols-2 gap-3 sm:grid-cols-3" role="radiogroup" :aria-label="t('characters.choose')">
    <button
      v-for="(id, i) in CHARACTER_IDS"
      :key="id"
      type="button"
      role="radio"
      :aria-checked="model === id"
      class="card relative flex flex-col items-center rounded-2xl border p-3 transition-[box-shadow,border-color] duration-200"
      :class="model === id ? 'border-white/70' : 'border-white/10 hover:border-white/30'"
      :style="{
        '--glow': characterStyle(id).glow,
        boxShadow: model === id ? `0 0 26px ${characterStyle(id).glow}` : undefined,
      }"
      @pointermove="tilt"
      @pointerleave="untilt"
      @click="choose(id)"
    >
      <div class="floaty" :style="{ animationDelay: `${i * 0.35}s` }" :class="{ spin: spinning === id }">
        <CharacterSvg :character="id" :pose="model === id ? 'happy' : 'idle'" :size="84" />
      </div>
      <span class="mt-2 text-sm font-semibold">{{ t(`characters.${id}`) }}</span>
      <span v-if="model === id" class="absolute right-2 top-2 rounded-full bg-white/90 px-2 text-[10px] font-bold text-black">
        {{ t('characters.selected') }}
      </span>
    </button>
  </div>
</template>

<style scoped>
.card {
  background: radial-gradient(circle at 50% 30%, color-mix(in srgb, var(--glow) 22%, transparent), rgba(10, 7, 24, 0.7) 70%);
  transition: transform 0.15s ease;
}
.floaty {
  animation: float 4.5s ease-in-out infinite;
}
.card:hover {
  box-shadow: 0 0 20px var(--glow);
}
.floaty.spin {
  animation: spin-flash 0.65s ease;
}
@keyframes spin-flash {
  0% { transform: rotateY(0); filter: brightness(1); }
  50% { filter: brightness(2.2); }
  100% { transform: rotateY(360deg); filter: brightness(1); }
}
</style>
