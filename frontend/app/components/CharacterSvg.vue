<script setup lang="ts">
import { characterStyle } from '~/utils/characters'

type Pose = 'idle' | 'wave' | 'cover' | 'hit' | 'happy' | 'walk'

const props = withDefaults(
  defineProps<{
    character?: string | null
    pose?: Pose
    size?: number
    blink?: boolean
    label?: string
  }>(),
  { character: 'red_shadow', pose: 'idle', size: 120, blink: true, label: '' },
)

const { t } = useI18n()
const uid = String(useId() ?? Math.random().toString(36).slice(2)).replace(/[^a-zA-Z0-9_-]/g, '')
const style = computed(() => characterStyle(props.character))
const id = computed(() => style.value.id)
const gradId = computed(() => `body-${uid}`)
const glowId = computed(() => `glow-${uid}`)
const aria = computed(() => props.label || t(`characters.${id.value}`))
const eyeColor = computed(() => (id.value === 'red_shadow' ? style.value.glow : '#0b0618'))
</script>

<template>
  <svg
    :width="size"
    :height="size * 1.25"
    viewBox="0 0 120 150"
    role="img"
    :aria-label="aria"
    class="character"
    :class="[`pose-${pose}`, `char-${id}`]"
  >
    <defs>
      <radialGradient :id="gradId" cx="38%" cy="30%" r="75%">
        <stop offset="0%" :stop-color="style.glow" stop-opacity="0.9" />
        <stop offset="45%" :stop-color="style.body" />
        <stop offset="100%" :stop-color="style.shade" />
      </radialGradient>
      <filter :id="glowId" x="-30%" y="-30%" width="160%" height="160%">
        <feGaussianBlur stdDeviation="3" result="b" />
        <feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge>
      </filter>
    </defs>

    <ellipse cx="60" cy="144" rx="30" ry="5" fill="#000" opacity="0.35" class="shadow" />

    <g class="figure" :filter="id === 'purple_phantom' ? `url(#${glowId})` : undefined">
      <!-- backpack -->
      <rect v-if="id === 'yellow_explorer'" x="20" y="80" width="18" height="34" rx="6" fill="#8a5a12" />

      <!-- legs or phantom tail -->
      <template v-if="id === 'purple_phantom'">
        <path
          class="tail"
          d="M32 108 Q36 136 46 122 Q53 140 60 122 Q67 140 74 122 Q84 136 88 108 Z"
          :fill="`url(#${gradId})`"
          opacity="0.9"
        />
      </template>
      <template v-else>
        <rect class="leg leg-l" x="41" y="116" width="15" height="22" rx="7" :fill="style.shade" />
        <rect class="leg leg-r" x="64" y="116" width="15" height="22" rx="7" :fill="style.shade" />
      </template>

      <!-- body -->
      <rect x="32" y="74" width="56" height="50" rx="22" :fill="`url(#${gradId})`" />
      <path v-if="id === 'blue_guardian'" d="M60 86 L72 91 L70 104 L60 111 L50 104 L48 91 Z" fill="#cfe9ff" opacity="0.85" />
      <path v-if="id === 'black_agent'" d="M56 80 L64 80 L66 86 L60 108 L54 86 Z" fill="#3dd6ff" />
      <path v-if="id === 'red_shadow'" d="M34 92 Q60 104 86 92 L86 100 Q60 112 34 100 Z" fill="#7f0d2a" opacity="0.8" />

      <!-- arms -->
      <g class="arm arm-l"><rect x="20" y="80" width="13" height="30" rx="6.5" :fill="style.body" /></g>
      <g class="arm arm-r"><rect x="87" y="80" width="13" height="30" rx="6.5" :fill="style.body" /></g>

      <!-- antennae -->
      <g v-if="id === 'blue_guardian'">
        <line x1="60" y1="16" x2="60" y2="4" stroke="#cfe9ff" stroke-width="3" />
        <circle cx="60" cy="4" r="4" fill="#3dd6ff" />
      </g>
      <g v-if="id === 'green_phantom'" fill="none" stroke="#11683a" stroke-width="3">
        <path d="M44 20 Q36 6 30 8" />
        <path d="M76 20 Q84 6 90 8" />
        <circle cx="30" cy="8" r="4" fill="#39ff9f" stroke="none" />
        <circle cx="90" cy="8" r="4" fill="#39ff9f" stroke="none" />
      </g>

      <!-- head -->
      <circle cx="60" cy="50" r="36" :fill="`url(#${gradId})`" />

      <!-- hood -->
      <path
        v-if="id === 'red_shadow'"
        d="M22 58 Q20 8 60 8 Q100 8 98 58 L90 60 Q90 22 60 22 Q30 22 30 60 Z"
        fill="#5c0a20"
      />
      <!-- helmet band -->
      <rect v-if="id === 'blue_guardian'" x="26" y="26" width="68" height="9" rx="4.5" fill="#cfe9ff" opacity="0.75" />
      <!-- goggles on forehead -->
      <g v-if="id === 'yellow_explorer'">
        <rect x="26" y="25" width="68" height="6" rx="3" fill="#5b3d0a" />
        <circle cx="47" cy="28" r="8" fill="#3dd6ff" stroke="#5b3d0a" stroke-width="3" />
        <circle cx="73" cy="28" r="8" fill="#3dd6ff" stroke="#5b3d0a" stroke-width="3" />
      </g>

      <!-- eyes -->
      <g class="eyes" :class="{ blinking: blink }">
        <ellipse cx="47" cy="52" rx="9" ry="11" fill="#fff" />
        <ellipse cx="73" cy="52" rx="9" ry="11" fill="#fff" />
        <circle class="pupil" cx="48" cy="54" r="4.5" :fill="eyeColor" />
        <circle class="pupil" cx="74" cy="54" r="4.5" :fill="eyeColor" />
        <template v-if="id === 'green_phantom'">
          <ellipse cx="60" cy="33" rx="6" ry="7" fill="#fff" />
          <circle class="pupil" cx="60" cy="34" r="3" fill="#0b0618" />
        </template>
      </g>
      <!-- sunglasses -->
      <g v-if="id === 'black_agent'">
        <rect x="35" y="44" width="23" height="15" rx="5" fill="#05030d" />
        <rect x="62" y="44" width="23" height="15" rx="5" fill="#05030d" />
        <rect x="56" y="48" width="8" height="3" fill="#05030d" />
        <rect x="39" y="47" width="8" height="3" rx="1.5" fill="#3dd6ff" opacity="0.8" />
        <rect x="66" y="47" width="8" height="3" rx="1.5" fill="#3dd6ff" opacity="0.8" />
      </g>

      <!-- mouth -->
      <path v-if="pose === 'happy' || pose === 'wave'" d="M50 68 Q60 78 70 68" stroke="#0b0618" stroke-width="3" fill="none" stroke-linecap="round" />
      <ellipse v-else-if="pose === 'hit'" cx="60" cy="71" rx="4" ry="5" fill="#0b0618" />
      <path v-else-if="pose !== 'cover'" d="M53 69 Q60 73 67 69" stroke="#0b0618" stroke-width="3" fill="none" stroke-linecap="round" />

      <!-- hands over eyes -->
      <g v-if="pose === 'cover'" class="hands">
        <ellipse cx="47" cy="53" rx="13" ry="11" :fill="style.body" stroke="#00000033" />
        <ellipse cx="73" cy="53" rx="13" ry="11" :fill="style.body" stroke="#00000033" />
      </g>

      <!-- hit flash -->
      <circle v-if="pose === 'hit'" class="flash" cx="60" cy="60" r="48" fill="#fff" />
    </g>
  </svg>
</template>

<style scoped>
.character {
  overflow: visible;
  display: block;
}
.figure {
  transform-box: fill-box;
  transform-origin: 50% 100%;
}
.eyes.blinking {
  transform-box: fill-box;
  transform-origin: 50% 50%;
  animation: blink 5s infinite;
}
@keyframes blink {
  0%, 92%, 100% { transform: scaleY(1); }
  95% { transform: scaleY(0.1); }
}
.arm {
  transform-box: fill-box;
}
.arm-l { transform-origin: 70% 10%; }
.arm-r { transform-origin: 30% 10%; }

.pose-wave .arm-r {
  animation: wave 0.9s ease-in-out 3;
  transform: rotate(-150deg);
}
@keyframes wave {
  0%, 100% { transform: rotate(-150deg); }
  50% { transform: rotate(-115deg); }
}
.pose-happy .arm-l { transform: rotate(140deg); }
.pose-happy .arm-r { transform: rotate(-140deg); }
.pose-happy .figure { animation: hop 0.6s ease-in-out infinite; }
@keyframes hop {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-8px); }
}
.pose-cover .arm-l { transform: rotate(150deg); }
.pose-cover .arm-r { transform: rotate(-150deg); }

.pose-hit .figure { animation: recoil 0.6s ease; }
@keyframes recoil {
  0% { transform: translateX(0) rotate(0); }
  30% { transform: translateX(-10px) rotate(-14deg); }
  60% { transform: translateX(6px) rotate(8deg); }
  100% { transform: translateX(0) rotate(0); }
}
.flash { animation: flash 0.5s ease forwards; }
@keyframes flash {
  from { opacity: 0.85; }
  to { opacity: 0; }
}

.pose-walk .leg-l { animation: step 0.5s ease-in-out infinite; }
.pose-walk .leg-r { animation: step 0.5s ease-in-out infinite reverse; }
.pose-walk .figure { animation: bob 0.5s ease-in-out infinite; }
@keyframes step {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-5px); }
}
@keyframes bob {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-3px); }
}
.tail { animation: tail 1.6s ease-in-out infinite; transform-box: fill-box; transform-origin: 50% 0; }
@keyframes tail {
  0%, 100% { transform: skewX(0); }
  50% { transform: skewX(6deg); }
}
</style>
