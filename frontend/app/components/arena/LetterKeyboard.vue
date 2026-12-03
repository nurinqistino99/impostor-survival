<script setup lang="ts">
const props = defineProps<{
  correct: string[]
  wrong: string[]
  locked: string | null
  disabled: boolean
  scanMode: boolean
  flash: { letter: string; kind: 'good' | 'bad'; n: number } | null
}>()
const emit = defineEmits<{ press: [letter: string] }>()
const { t } = useI18n()
const rows = ['QWERTYUIOP', 'ASDFGHJKL', 'ZXCVBNM']

function state(l: string) {
  if (props.correct.includes(l)) return 'good'
  if (props.wrong.includes(l)) return 'bad'
  if (props.locked === l) return 'locked'
  return 'free'
}
function keyClass(l: string): string[] {
  const out = [`k-${state(l)}`]
  if (props.scanMode && state(l) === 'free') out.push('scan')
  if (props.flash && props.flash.letter === l) out.push('pop', `pop-${props.flash.kind}`)
  return out
}
function label(l: string) {
  const s = state(l)
  return s === 'free' ? l : `${l}, ${t(`arena.key_${s}`)}`
}
</script>

<template>
  <div class="space-y-2" role="group" :aria-label="t('arena.keyboard')">
    <div v-for="row in rows" :key="row" class="flex justify-center gap-1 sm:gap-1.5">
      <button
        v-for="l in row.split('')"
        :key="`${l}-${flash && flash.letter === l ? flash.n : 0}`"
        type="button"
        class="key"
        :class="keyClass(l)"
        :disabled="disabled || state(l) === 'good' || state(l) === 'bad' || (state(l) === 'locked' && !scanMode)"
        :aria-label="label(l)"
        @click="emit('press', l)"
      >
        {{ l }}
        <span v-if="state(l) === 'locked'" class="lock" aria-hidden="true">🔒</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.key {
  position: relative;
  width: 2.1rem;
  height: 2.8rem;
  border-radius: 0.6rem;
  font-weight: 800;
  background: rgba(255, 255, 255, 0.07);
  border: 1px solid rgba(177, 92, 255, 0.4);
  transition: transform 0.1s, background 0.2s, box-shadow 0.2s;
}
@media (min-width: 640px) {
  .key { width: 2.8rem; height: 3.1rem; }
}
.key:hover:not(:disabled) {
  background: rgba(177, 92, 255, 0.25);
  box-shadow: 0 0 12px rgba(177, 92, 255, 0.6);
}
.key:active:not(:disabled) {
  transform: scale(0.9);
}
.key:disabled {
  cursor: not-allowed;
}
.k-good {
  background: rgba(57, 255, 159, 0.25);
  border-color: #39ff9f;
  color: #c9ffe6;
}
.k-bad {
  background: rgba(255, 61, 110, 0.18);
  border-color: rgba(255, 61, 110, 0.6);
  color: rgba(255, 255, 255, 0.45);
  text-decoration: line-through;
}
.k-locked {
  border-color: #ff3d6e;
  animation: locked 0.7s steps(2) infinite;
}
@keyframes locked {
  50% { background: rgba(255, 61, 110, 0.4); }
}
.lock {
  position: absolute;
  top: -6px;
  right: -4px;
  font-size: 0.7rem;
}
.scan {
  border-color: #3dd6ff;
  box-shadow: 0 0 10px rgba(61, 214, 255, 0.5);
}
.pop {
  animation: bounce 0.35s ease;
}
.pop-good {
  box-shadow: 0 0 22px #39ff9f;
}
.pop-bad {
  animation: shake 0.4s ease;
  box-shadow: 0 0 22px #ff3d6e;
}
@keyframes bounce {
  50% { transform: scale(1.2); }
}
</style>
