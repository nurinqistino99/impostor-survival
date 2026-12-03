<script setup lang="ts">
const colors = ['#ff3d6e', '#3dd6ff', '#b15cff', '#39ff9f', '#ffd34d']
const count = typeof window !== 'undefined' && window.innerWidth < 640 ? 24 : 48
const pieces = Array.from({ length: count }, (_, i) => ({
  left: `${Math.random() * 100}%`,
  delay: `${Math.random() * 0.8}s`,
  duration: `${2.2 + Math.random() * 1.6}s`,
  color: colors[i % colors.length],
  rotate: `${Math.random() * 360}deg`,
}))
</script>

<template>
  <div class="particles pointer-events-none fixed inset-0 z-[60] overflow-hidden" aria-hidden="true">
    <span
      v-for="(p, i) in pieces"
      :key="i"
      class="piece"
      :style="{ left: p.left, background: p.color, animationDelay: p.delay, animationDuration: p.duration, transform: `rotate(${p.rotate})` }"
    />
    <span class="firework" style="left: 20%; top: 25%" />
    <span class="firework" style="left: 75%; top: 20%; animation-delay: 0.6s" />
    <span class="firework" style="left: 50%; top: 35%; animation-delay: 1.1s" />
  </div>
</template>

<style scoped>
.piece {
  position: absolute;
  top: -20px;
  width: 9px;
  height: 14px;
  border-radius: 2px;
  animation: fall linear forwards;
}
@keyframes fall {
  to { transform: translateY(110vh) rotate(720deg); opacity: 0.6; }
}
.firework {
  position: absolute;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  box-shadow:
    0 -40px #ffd34d, 28px -28px #3dd6ff, 40px 0 #ff3d6e, 28px 28px #39ff9f,
    0 40px #b15cff, -28px 28px #ffd34d, -40px 0 #3dd6ff, -28px -28px #ff3d6e;
  opacity: 0;
  animation: burst 1.2s ease-out 3;
}
@keyframes burst {
  0% { transform: scale(0.1); opacity: 1; }
  100% { transform: scale(1.6); opacity: 0; }
}
</style>
