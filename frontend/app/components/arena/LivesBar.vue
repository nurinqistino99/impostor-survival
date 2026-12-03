<script setup lang="ts">
const props = defineProps<{ lives: number; max: number }>()
const { t } = useI18n()
const cracking = ref<number[]>([])

watch(
  () => props.lives,
  (now, before) => {
    if (before === undefined || now >= before) return
    const lost = Array.from({ length: before - now }, (_, i) => now + i)
    cracking.value = lost
    setTimeout(() => (cracking.value = []), 900)
  },
)
</script>

<template>
  <div class="flex items-center gap-1.5" role="meter" :aria-valuenow="lives" :aria-valuemin="0" :aria-valuemax="max" :aria-label="t('arena.lives', { n: lives })">
    <span
      v-for="i in max"
      :key="i"
      class="cell"
      :class="{ full: i - 1 < lives, crack: cracking.includes(i - 1) }"
    />
    <span class="ml-1 font-display text-sm font-bold">{{ lives }}</span>
  </div>
</template>

<style scoped>
.cell {
  width: 12px;
  height: 22px;
  border-radius: 4px;
  border: 1px solid rgba(57, 255, 159, 0.4);
  background: rgba(255, 255, 255, 0.05);
}
.cell.full {
  background: linear-gradient(#a8ffd6, #39ff9f);
  box-shadow: 0 0 10px rgba(57, 255, 159, 0.75);
  animation: energy 2.4s ease-in-out infinite;
}
@keyframes energy {
  50% { filter: brightness(1.25); }
}
.cell.crack {
  background: #ff3d6e;
  animation: crack 0.9s ease forwards;
}
@keyframes crack {
  0% { transform: scale(1.3); box-shadow: 0 0 18px #ff3d6e; }
  40% { transform: skewX(12deg); }
  100% { opacity: 0.25; transform: none; background: rgba(255, 255, 255, 0.05); box-shadow: none; }
}
</style>
