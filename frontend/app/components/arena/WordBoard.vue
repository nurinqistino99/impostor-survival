<script setup lang="ts">
const props = defineProps<{
  pattern: (string | null)[]
  reveal?: string | null
  scanning?: boolean
  revealDelay?: number
}>()
const { t } = useI18n()
const fresh = ref(new Set<number>())
let timer: ReturnType<typeof setTimeout> | undefined

watch(
  () => props.pattern.slice(),
  (now, before) => {
    if (!before) return
    const changed = new Set<number>()
    now.forEach((c, i) => {
      if (c && !before[i]) changed.add(i)
    })
    if (changed.size) {
      fresh.value = changed
      clearTimeout(timer)
      timer = setTimeout(() => (fresh.value = new Set()), 700)
    }
  },
)

function cell(i: number): { text: string; missed: boolean } {
  const open = props.pattern[i]
  if (open) return { text: open, missed: false }
  if (props.reveal) return { text: props.reveal[i] ?? '', missed: true }
  return { text: '', missed: false }
}

const spoken = computed(() =>
  props.pattern.map((c, i) => c ?? (props.reveal ? props.reveal[i] : t('arena.blank'))).join(' '),
)
</script>

<template>
  <div class="relative">
    <div class="flex flex-wrap justify-center gap-2 sm:gap-3" role="img" :aria-label="t('arena.word_label', { word: spoken })">
      <span
        v-for="(_, i) in pattern"
        :key="i"
        class="slot"
        :class="{ open: !!pattern[i], flip: fresh.has(i), missed: cell(i).missed }"
        :style="cell(i).missed ? { animationDelay: `${(revealDelay ?? 0) + i * 0.18}s` } : undefined"
      >
        {{ cell(i).text }}
      </span>
    </div>
    <div v-if="scanning" class="radar particles" aria-hidden="true" />
  </div>
</template>

<style scoped>
.slot {
  display: inline-flex;
  width: 2.3rem;
  height: 2.9rem;
  align-items: center;
  justify-content: center;
  border-bottom: 3px solid rgba(177, 92, 255, 0.85);
  background: rgba(255, 255, 255, 0.03);
  border-radius: 8px 8px 2px 2px;
  font-family: var(--font-display);
  font-size: 1.6rem;
  font-weight: 800;
}
@media (min-width: 640px) {
  .slot { width: 2.9rem; height: 3.4rem; font-size: 2rem; }
}
.slot.open {
  color: #39ff9f;
  text-shadow: 0 0 12px rgba(57, 255, 159, 0.7);
  border-bottom-color: #39ff9f;
}
.slot.flip {
  animation: flip 0.6s ease;
}
@keyframes flip {
  0% { transform: rotateX(90deg); }
  100% { transform: rotateX(0); }
}
.slot.missed {
  color: #ff8fab;
  border-bottom-color: #ff3d6e;
  opacity: 0;
  animation: reveal 0.35s ease forwards;
}
@keyframes reveal {
  from { opacity: 0; transform: translateY(-10px); }
  to { opacity: 1; transform: none; }
}
.radar {
  position: absolute;
  inset: -10px;
  border-radius: 12px;
  background: linear-gradient(90deg, transparent, rgba(61, 214, 255, 0.45), transparent);
  background-size: 30% 100%;
  background-repeat: no-repeat;
  animation: sweep 1s linear;
  pointer-events: none;
}
@keyframes sweep {
  from { background-position: -30% 0; }
  to { background-position: 130% 0; }
}
</style>
