<script setup lang="ts">
import { STATIONS } from '~/utils/constants'

const props = withDefaults(
  defineProps<{
    station: number
    character: string
    locked?: string | null
    pose?: 'idle' | 'hit' | 'happy' | 'walk' | 'cover' | 'wave'
    finale?: 'none' | 'won' | 'lost'
  }>(),
  { locked: null, pose: 'idle', finale: 'none' },
)

const { t } = useI18n()

type Pt = [number, number]

/** Room rectangles (original top-down layout) and the point the character stands on. */
const ROOMS: { key: (typeof STATIONS)[number]; x: number; y: number; w: number; h: number; spot: Pt; floor: string }[] = [
  { key: 'cafeteria', x: 50, y: 30, w: 260, h: 170, spot: [180, 125], floor: '#1d2a4a' },
  { key: 'reactor', x: 60, y: 260, w: 240, h: 140, spot: [180, 335], floor: '#2a1a3d' },
  { key: 'electrical', x: 380, y: 265, w: 190, h: 135, spot: [475, 335], floor: '#2b2a17' },
  { key: 'navigation', x: 370, y: 30, w: 210, h: 170, spot: [475, 125], floor: '#16303a' },
  { key: 'airlock', x: 660, y: 140, w: 160, h: 140, spot: [740, 215], floor: '#3a1720' },
  { key: 'escape_pod', x: 870, y: 160, w: 110, h: 110, spot: [925, 215], floor: '#3a3216' },
]

/** Walking route from each station to the next (through the corridors). */
const ROUTES: Pt[][] = [
  [[180, 125], [180, 335]],
  [[180, 335], [475, 335]],
  [[475, 335], [475, 125]],
  [[475, 125], [740, 125], [740, 215]],
  [[740, 215], [925, 215]],
]

const CORRIDORS: { d: string; from: number }[] = [
  { d: 'M180 200 V260', from: 0 },
  { d: 'M300 335 H380', from: 1 },
  { d: 'M475 200 V265', from: 2 },
  { d: 'M580 125 H740 V140', from: 3 },
  { d: 'M820 215 H870', from: 4 },
]

const pos = ref<Pt>([...ROOMS[Math.min(props.station, 5)]!.spot] as Pt)
const walking = ref(false)
let frame = 0

function pathBetween(from: number, to: number): Pt[] {
  const pts: Pt[] = [ROOMS[from]!.spot]
  for (let s = from; s < to; s++) pts.push(...ROUTES[s]!.slice(1))
  return pts
}

function walk(from: number, to: number) {
  cancelAnimationFrame(frame)
  const pts = pathBetween(from, to)
  const reduce = document.documentElement.classList.contains('reduce-motion')
  if (reduce || pts.length < 2) {
    pos.value = [...pts[pts.length - 1]!] as Pt
    return
  }
  const lengths = pts.slice(1).map((p, i) => Math.hypot(p[0] - pts[i]![0], p[1] - pts[i]![1]))
  const total = lengths.reduce((a, b) => a + b, 0)
  const duration = Math.min(3200, 900 + total * 2.2)
  const start = performance.now()
  walking.value = true
  const step = (now: number) => {
    const p = Math.min(1, (now - start) / duration)
    let dist = p * total
    let i = 0
    while (i < lengths.length - 1 && dist > lengths[i]!) {
      dist -= lengths[i]!
      i++
    }
    const a = pts[i]!
    const b = pts[i + 1]!
    const f = lengths[i] ? dist / lengths[i]! : 1
    pos.value = [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]
    if (p < 1) frame = requestAnimationFrame(step)
    else walking.value = false
  }
  frame = requestAnimationFrame(step)
}

watch(
  () => props.station,
  (now, before) => {
    if (before === undefined || now === before) return
    if (now > before) walk(Math.min(before, 5), Math.min(now, 5))
    else pos.value = [...ROOMS[Math.min(now, 5)]!.spot] as Pt
  },
)
onBeforeUnmount(() => cancelAnimationFrame(frame))

const shownPose = computed(() => (walking.value ? 'walk' : props.pose))
const CHAR = 52
</script>

<template>
  <div class="ship glass relative overflow-hidden p-2 sm:p-3" :class="[`finale-${finale}`, { sabotaged: !!locked }]">
    <svg viewBox="0 0 1000 420" class="block h-auto w-full" role="img" :aria-label="t('arena.map_label', { station: t(`stations.${STATIONS[station]}`) })">
      <defs>
        <pattern id="floor-grid" width="20" height="20" patternUnits="userSpaceOnUse">
          <path d="M20 0 H0 V20" fill="none" stroke="rgba(255,255,255,0.05)" stroke-width="1" />
        </pattern>
        <pattern id="hazard" width="16" height="16" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="8" height="16" fill="#ffd34d" /><rect x="8" width="8" height="16" fill="#1a1030" />
        </pattern>
        <radialGradient id="core-glow">
          <stop offset="0%" stop-color="#d6a8ff" /><stop offset="60%" stop-color="#9d4dff" /><stop offset="100%" stop-color="#9d4dff" stop-opacity="0" />
        </radialGradient>
      </defs>

      <!-- hull -->
      <path
        d="M30 20 H600 Q640 20 650 60 V130 H830 Q860 130 860 150 V290 Q860 300 830 300 H650 V380 Q640 410 600 410 H30 Q20 410 20 400 V30 Q20 20 30 20 Z"
        fill="#0b0820" stroke="#3a2f6b" stroke-width="4"
      />

      <!-- corridors -->
      <g fill="none" stroke-linecap="square">
        <path v-for="c in CORRIDORS" :key="c.d" :d="c.d" stroke="#141032" stroke-width="44" />
        <path v-for="c in CORRIDORS" :key="`${c.d}-g`" :d="c.d" stroke-width="6" class="lane" :class="{ lit: c.from < station }" />
      </g>

      <!-- rooms -->
      <g v-for="(r, i) in ROOMS" :key="r.key" class="room" :class="{ visited: i <= station, current: i === station, fog: i > station + 1 }">
        <rect :x="r.x" :y="r.y" :width="r.w" :height="r.h" rx="18" :fill="r.floor" />
        <rect :x="r.x" :y="r.y" :width="r.w" :height="r.h" rx="18" fill="url(#floor-grid)" />
        <rect :x="r.x" :y="r.y" :width="r.w" :height="r.h" rx="18" fill="none" class="wall" />

        <!-- props -->
        <g v-if="r.key === 'cafeteria'" fill="#2f4372" stroke="#4d6bb0" stroke-width="2">
          <circle cx="120" cy="90" r="22" /><circle cx="240" cy="90" r="22" /><circle cx="120" cy="160" r="20" /><circle cx="240" cy="160" r="20" />
          <rect x="150" y="45" width="60" height="14" rx="4" fill="#4d6bb0" />
        </g>
        <g v-else-if="r.key === 'reactor'">
          <circle cx="110" cy="330" r="34" fill="url(#core-glow)" class="core" />
          <circle cx="110" cy="330" r="16" fill="#e9d5ff" />
          <rect x="230" y="285" width="44" height="22" rx="4" fill="#4b2a70" /><rect x="230" y="360" width="44" height="22" rx="4" fill="#4b2a70" />
        </g>
        <g v-else-if="r.key === 'electrical'">
          <rect v-for="n in 3" :key="n" :x="392 + (n - 1) * 30" y="278" width="22" height="34" rx="3" fill="#3d3a1d" stroke="#8a8030" />
          <circle v-for="n in 3" :key="`l${n}`" :cx="403 + (n - 1) * 30" cy="288" r="3" class="blinker" :style="{ animationDelay: `${n * 0.3}s` }" />
          <path d="M520 290 l-10 18 h10 l-8 18" stroke="#ffd34d" stroke-width="3" fill="none" />
        </g>
        <g v-else-if="r.key === 'navigation'">
          <path d="M395 45 Q475 15 555 45" stroke="#3dd6ff" stroke-width="6" fill="none" opacity="0.7" />
          <rect x="440" y="160" width="70" height="22" rx="6" fill="#1f4f60" stroke="#3dd6ff" />
          <circle cx="545" cy="170" r="10" fill="none" stroke="#3dd6ff" stroke-width="2" class="radar" />
        </g>
        <g v-else-if="r.key === 'airlock'">
          <rect x="800" y="165" width="20" height="90" fill="url(#hazard)" class="airlock-door" />
          <text x="730" y="168" text-anchor="middle" font-size="13" fill="#ff8fab" font-weight="700">⚠ {{ t('arena.vacuum') }}</text>
        </g>
        <g v-else-if="r.key === 'escape_pod'" class="pod">
          <rect x="895" y="190" width="60" height="50" rx="22" fill="#ffd34d" stroke="#b8860b" stroke-width="3" />
          <circle cx="925" cy="208" r="9" fill="#3dd6ff" />
          <path d="M955 205 l20 -8 v36 l-20 -8 z" class="flame" fill="#ff8a3d" />
        </g>

        <text
          v-if="r.key === 'escape_pod'"
          :x="r.x + r.w"
          :y="r.y + r.h + 26"
          text-anchor="end"
          class="room-label"
        >{{ t(`stations.${r.key}`) }}</text>
        <text v-else :x="r.x + r.w / 2" :y="r.y + r.h - 10" text-anchor="middle" class="room-label">{{ t(`stations.${r.key}`) }}</text>
      </g>

      <!-- sabotage red lights -->
      <g v-if="locked" class="particles">
        <circle v-for="(r, i) in ROOMS" :key="`alarm-${i}`" :cx="r.x + 16" :cy="r.y + 16" r="7" class="alarm-light" />
      </g>

      <!-- character -->
      <g :transform="`translate(${pos[0] - CHAR / 2}, ${pos[1] - CHAR * 1.15})`">
        <g class="walker">
          <ellipse :cx="CHAR / 2" :cy="CHAR * 1.22" :rx="CHAR / 2.6" ry="6" fill="#000" opacity="0.35" />
          <CharacterSvg :character="character" :pose="shownPose" :size="CHAR" />
        </g>
      </g>

    </svg>

    <div class="alarm-wash" aria-hidden="true" />
    <p class="sr-only" aria-live="polite">{{ t('arena.station_now', { station: t(`stations.${STATIONS[station]}`) }) }}</p>
  </div>
</template>

<style scoped>
.wall {
  stroke: #3a2f6b;
  stroke-width: 4;
}
.room {
  transition: opacity 0.6s ease;
}
.room.fog {
  opacity: 0.35;
}
.room.visited .wall {
  stroke: #3dd6ff;
}
.room.current .wall {
  stroke: #39ff9f;
  stroke-width: 5;
  animation: room-pulse 1.6s ease-in-out infinite;
}
@keyframes room-pulse {
  0%, 100% { filter: drop-shadow(0 0 2px #39ff9f); }
  50% { filter: drop-shadow(0 0 12px #39ff9f); }
}
.room-label {
  font-size: 20px;
  font-weight: 800;
  fill: rgba(255, 255, 255, 0.85);
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.lane {
  stroke: rgba(255, 255, 255, 0.08);
  stroke-dasharray: 10 8;
}
.lane.lit {
  stroke: #3dd6ff;
  filter: drop-shadow(0 0 6px #3dd6ff);
  animation: lane-flow 1.2s linear infinite;
}
@keyframes lane-flow {
  to { stroke-dashoffset: -36; }
}
.core {
  transform-box: fill-box;
  transform-origin: center;
  animation: core 2.4s ease-in-out infinite;
}
@keyframes core {
  50% { transform: scale(1.18); opacity: 0.75; }
}
.blinker {
  fill: #39ff9f;
  animation: blink-light 1.2s steps(2) infinite;
}
@keyframes blink-light {
  50% { fill: #ff3d6e; }
}
.radar {
  transform-box: fill-box;
  transform-origin: center;
  animation: radar 2s ease-out infinite;
}
@keyframes radar {
  from { transform: scale(0.4); opacity: 1; }
  to { transform: scale(2.4); opacity: 0; }
}
.flame {
  opacity: 0;
}
.alarm-light {
  fill: #ff3d6e;
  filter: drop-shadow(0 0 8px #ff3d6e);
  animation: alarm-blink 0.6s steps(2) infinite;
}
@keyframes alarm-blink {
  50% { opacity: 0.15; }
}
.sabotaged {
  border-color: rgba(255, 61, 110, 0.6);
}

/* win: character enters the pod, the pod launches */
.finale-won .walker {
  animation: into-pod 0.9s ease-in forwards 0.3s;
}
@keyframes into-pod {
  to { opacity: 0; }
}
.finale-won .pod {
  animation: launch 1.8s ease-in forwards 1.3s;
}
.finale-won .flame {
  opacity: 1;
  animation: flicker 0.12s linear infinite;
}
@keyframes launch {
  0% { transform: translateX(0); }
  10% { transform: translateX(-3px); }
  20% { transform: translateX(3px); }
  100% { transform: translateX(260px) translateY(-60px); opacity: 0; }
}
@keyframes flicker {
  50% { opacity: 0.5; }
}

/* lose: alarm, airlock opens, character is pulled into space */
.alarm-wash {
  position: absolute;
  inset: 0;
  pointer-events: none;
  opacity: 0;
  background: radial-gradient(circle at 75% 50%, rgba(255, 61, 110, 0.45), transparent 70%);
}
.finale-lost .alarm-wash {
  animation: alarm-wash 0.5s steps(2) 6;
}
@keyframes alarm-wash {
  50% { opacity: 1; }
}
.finale-lost .airlock-door {
  animation: door-open 0.6s ease forwards 0.5s;
}
@keyframes door-open {
  to { transform: translateY(-90px); opacity: 0.2; }
}
.finale-lost .walker {
  animation: pulled-out 1.8s ease-in forwards 1s;
}
@keyframes pulled-out {
  to { transform: translate(1100px, 120px) rotate(720deg) scale(0.1); opacity: 0; }
}
</style>