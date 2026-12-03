<script setup lang="ts">
const layers = [
  { count: 70, size: 1, speed: 120 },
  { count: 35, size: 2, speed: 80 },
  { count: 14, size: 3, speed: 50 },
]
function shadows(count: number, seed: number) {
  let x = seed
  const rand = () => ((x = (x * 9301 + 49297) % 233280) / 233280)
  return Array.from({ length: count }, () => `${Math.floor(rand() * 2000)}px ${Math.floor(rand() * 2000)}px rgba(255,255,255,${(0.4 + rand() * 0.6).toFixed(2)})`).join(',')
}
const styles = layers.map((l, i) => ({
  width: `${l.size}px`,
  height: `${l.size}px`,
  boxShadow: shadows(l.count, i + 7),
  animationDuration: `${l.speed}s`,
}))
</script>

<template>
  <div class="pointer-events-none fixed inset-0 -z-10 overflow-hidden" aria-hidden="true">
    <div class="nebula" />
    <div v-for="(s, i) in styles" :key="i" class="stars" :style="s" />
    <div class="particles">
      <span class="shooting" style="top: 12%; left: 70%; animation-delay: 2s" />
      <span class="shooting" style="top: 35%; left: 90%; animation-delay: 9s" />
      <span class="shooting" style="top: 5%; left: 40%; animation-delay: 15s" />
    </div>
  </div>
</template>

<style scoped>
.nebula {
  position: absolute;
  inset: -20%;
  background:
    radial-gradient(40% 35% at 20% 25%, rgba(177, 92, 255, 0.22), transparent 70%),
    radial-gradient(35% 30% at 80% 70%, rgba(61, 214, 255, 0.16), transparent 70%),
    radial-gradient(30% 25% at 60% 15%, rgba(255, 61, 110, 0.12), transparent 70%);
  animation: nebula 18s ease-in-out infinite;
}
@keyframes nebula {
  0%, 100% { opacity: 0.75; transform: scale(1); }
  50% { opacity: 1; transform: scale(1.06); }
}
.stars {
  position: absolute;
  top: 0;
  left: 0;
  border-radius: 50%;
  background: transparent;
  animation: drift linear infinite;
}
.stars::after {
  content: '';
  position: absolute;
  top: 2000px;
  width: inherit;
  height: inherit;
  border-radius: 50%;
  box-shadow: inherit;
}
@keyframes drift {
  from { transform: translateY(0); }
  to { transform: translateY(-2000px); }
}
.shooting {
  position: absolute;
  width: 140px;
  height: 2px;
  background: linear-gradient(90deg, rgba(255, 255, 255, 0.9), transparent);
  transform: rotate(-30deg);
  opacity: 0;
  animation: shoot 20s linear infinite;
}
@keyframes shoot {
  0% { opacity: 0; transform: rotate(-30deg) translateX(0); }
  1% { opacity: 1; }
  4% { opacity: 0; transform: rotate(-30deg) translateX(-500px); }
  100% { opacity: 0; transform: rotate(-30deg) translateX(-500px); }
}
</style>
