<script setup lang="ts">
import type { LeaderboardRow } from '~/types/api'

const props = defineProps<{ row: LeaderboardRow | null; place: 1 | 2 | 3; delay: number }>()
const { t } = useI18n()
const shown = ref(0)
const score = useCountUp(() => (shown.value ? props.row?.total_score ?? 0 : 0), 1500)
onMounted(() => setTimeout(() => (shown.value = 1), props.delay * 1000 + 300))

const tone = computed(() => ({ 1: 'gold', 2: 'silver', 3: 'bronze' })[props.place])
const medalFill = computed(() => ({ 1: '#ffd34d', 2: '#d6e4ff', 3: '#f0a35e' })[props.place])
</script>

<template>
  <div class="podium-col flex flex-col items-center" :class="[`place-${place}`, tone]" :style="{ animationDelay: `${delay}s` }">
    <template v-if="row">
      <div class="relative">
        <svg v-if="place === 1" class="crown" viewBox="0 0 64 40" width="48" height="30" aria-hidden="true">
          <path d="M4 36 L8 10 L22 24 L32 4 L42 24 L56 10 L60 36 Z" fill="#ffd34d" stroke="#b8860b" stroke-width="2" />
          <circle cx="32" cy="4" r="3" fill="#ff3d6e" /><circle cx="8" cy="10" r="3" fill="#3dd6ff" /><circle cx="56" cy="10" r="3" fill="#3dd6ff" />
        </svg>
        <div :class="{ dance: place === 1 }"><CharacterSvg :character="row.selected_character" :pose="place === 1 ? 'happy' : 'idle'" :size="place === 1 ? 92 : 72" /></div>
        <template v-if="place === 1">
          <span v-for="n in 6" :key="n" class="sparkle particles" :style="{ left: `${10 + n * 14}%`, animationDelay: `${n * 0.35}s` }" aria-hidden="true">✦</span>
        </template>
      </div>
      <p class="mt-1 flex items-center gap-1.5 text-center font-semibold">
        <FlagIcon :code="row.country_code" size="0.95rem" />
        <span class="max-w-[8rem] truncate">{{ row.username }}</span>
      </p>
      <p class="font-mono text-[11px] text-white/60">{{ row.player_id }}</p>
      <p class="font-display text-lg font-bold">{{ score.toLocaleString() }}</p>
    </template>
    <template v-else>
      <div class="flex h-24 items-end opacity-40"><CharacterSvg character="black_agent" pose="idle" :size="64" :blink="false" /></div>
      <p class="mt-2 text-center text-xs text-white/60">{{ t('leaderboard.awaiting') }}</p>
    </template>

    <div class="stand mt-2 flex w-full flex-col items-center justify-start rounded-t-2xl pt-3">
      <svg viewBox="0 0 40 48" width="34" height="40" role="img" :aria-label="t(`leaderboard.place_${place}`)">
        <path d="M10 0 L20 16 L30 0 Z" :fill="place === 1 ? '#ff3d6e' : place === 2 ? '#3dd6ff' : '#b15cff'" />
        <circle cx="20" cy="30" r="15" :fill="medalFill" stroke="#00000055" stroke-width="2" />
        <text x="20" y="35" text-anchor="middle" font-size="14" font-weight="800" fill="#1a1030">{{ place }}</text>
      </svg>
      <span class="mt-1 text-xs font-bold uppercase tracking-widest">{{ t(`leaderboard.place_${place}`) }}</span>
    </div>
  </div>
</template>

<style scoped>
.podium-col {
  width: 31%;
  max-width: 220px;
  opacity: 0;
  transform: translateY(60px);
  animation: rise 0.8s cubic-bezier(0.34, 1.56, 0.64, 1) forwards;
}
@keyframes rise {
  to { opacity: 1; transform: none; }
}
.stand {
  border: 1px solid rgba(255, 255, 255, 0.15);
}
.place-1 .stand { height: 150px; }
.place-2 .stand { height: 115px; }
.place-3 .stand { height: 90px; }
@media (max-width: 640px) {
  .place-1 .stand { height: 110px; }
  .place-2 .stand { height: 84px; }
  .place-3 .stand { height: 66px; }
}
.gold .stand {
  background: linear-gradient(#ffd34d55, #ffd34d11);
  animation: gold-glow 2s ease-in-out infinite;
}
@keyframes gold-glow {
  0%, 100% { box-shadow: 0 0 22px rgba(255, 211, 77, 0.45); }
  50% { box-shadow: 0 0 44px rgba(255, 211, 77, 0.85); }
}
.silver .stand {
  background: linear-gradient(#d6e4ff44, #3dd6ff11);
  box-shadow: 0 0 26px rgba(61, 214, 255, 0.45);
}
.bronze .stand {
  background: linear-gradient(#f0a35e44, #ff8a3d11);
  box-shadow: 0 0 26px rgba(255, 138, 61, 0.45);
}
.crown {
  position: absolute;
  top: -26px;
  left: 50%;
  margin-left: -24px;
  z-index: 2;
  animation: bob 1.8s ease-in-out infinite;
}
@keyframes bob {
  50% { transform: translateY(-5px) rotate(-4deg); }
}
.dance {
  animation: dance 1.6s ease-in-out infinite;
}
@keyframes dance {
  0%, 100% { transform: rotate(0); }
  25% { transform: rotate(-6deg) translateY(-3px); }
  75% { transform: rotate(6deg) translateY(-3px); }
}
.sparkle {
  position: absolute;
  top: 10%;
  color: #ffe580;
  font-size: 0.8rem;
  animation: sparkle 2.1s ease-in-out infinite;
}
@keyframes sparkle {
  0%, 100% { opacity: 0; transform: translateY(0) scale(0.5); }
  50% { opacity: 1; transform: translateY(-14px) scale(1.1); }
}
</style>