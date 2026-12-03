<script setup lang="ts">
const { t } = useI18n()
const letters = ['C', 'O', 'M', 'E', 'T']
</script>

<template>
  <div class="glass relative overflow-hidden p-5" role="img" :aria-label="t('landing.demo_label')">
    <div class="mb-4 flex justify-center gap-2">
      <span v-for="(l, i) in letters" :key="i" class="slot">
        <span class="letter" :style="{ animationDelay: `${0.8 + i * 1.1}s` }">{{ l }}</span>
      </span>
    </div>
    <div class="relative h-24">
      <div class="track" />
      <span v-for="n in 6" :key="n" class="station" :style="{ left: `${(n - 1) * 20}%` }" />
      <div class="walker"><CharacterSvg character="yellow_explorer" pose="walk" :size="44" :blink="false" /></div>
      <div class="laser" />
    </div>
    <p class="mt-2 text-center text-xs text-white/60">{{ t('landing.demo_caption') }}</p>
  </div>
</template>

<style scoped>
.slot {
  display: inline-flex;
  width: 2.2rem;
  height: 2.6rem;
  align-items: center;
  justify-content: center;
  border-bottom: 3px solid #b15cff;
  font-family: var(--font-display);
  font-size: 1.4rem;
  font-weight: 800;
}
.letter {
  opacity: 0;
  animation: fill 8s infinite;
}
@keyframes fill {
  0% { opacity: 0; transform: rotateX(90deg); }
  8%, 85% { opacity: 1; transform: rotateX(0); color: #39ff9f; }
  95%, 100% { opacity: 0; }
}
.track {
  position: absolute;
  left: 2%;
  right: 2%;
  top: 70%;
  height: 4px;
  border-radius: 4px;
  background: linear-gradient(90deg, #3dd6ff, #b15cff, #ff3d6e);
  box-shadow: 0 0 12px rgba(177, 92, 255, 0.7);
}
.station {
  position: absolute;
  top: calc(70% - 6px);
  width: 16px;
  height: 16px;
  margin-left: 2%;
  border-radius: 50%;
  background: #120d28;
  border: 2px solid #3dd6ff;
}
.walker {
  position: absolute;
  bottom: 30%;
  left: 0;
  animation: walk 8s ease-in-out infinite;
}
@keyframes walk {
  0% { transform: translateX(0); }
  40% { transform: translateX(170%); }
  45%, 55% { transform: translateX(170%) rotate(-12deg); }
  60% { transform: translateX(170%); }
  95%, 100% { transform: translateX(560%); }
}
.laser {
  position: absolute;
  top: 20%;
  left: -10%;
  height: 3px;
  width: 40%;
  background: linear-gradient(90deg, transparent, #ff3d6e, #fff);
  box-shadow: 0 0 12px #ff3d6e;
  opacity: 0;
  animation: zap 8s infinite;
}
@keyframes zap {
  0%, 42% { opacity: 0; transform: translateX(0); }
  44% { opacity: 1; }
  50% { opacity: 0; transform: translateX(200%); }
  100% { opacity: 0; }
}
</style>
