<script setup lang="ts">
import type { GameView } from '~/types/api'
import { useAuthStore } from '~/stores/auth'
import { useToastStore } from '~/stores/toast'
import { ApiError } from '~/utils/apiError'
import { STATIONS } from '~/utils/constants'

definePageMeta({ access: 'player' })

interface MoveEvent {
  action: string
  input: string
  result: Record<string, unknown>
}
interface MoveResponse {
  game: GameView
  events: MoveEvent[]
  achievements_unlocked: { code: string; name: string; description: string }[]
  ai_warning?: 'key_rejected' | 'key_no_credit'
}
type Pose = 'idle' | 'hit' | 'happy' | 'walk'
type Overlay = null | 'won' | 'lost' | 'abandoned'

const { t } = useI18n()
useHead({ title: () => t('arena.title') })
const route = useRoute()
const auth = useAuthStore()
const toast = useToastStore()
const api = useApi()
const errorText = useErrorText()
const sound = useSound()
const setup = useSetup()

const gameId = computed(() => String(route.params.id))
const game = ref<GameView | null>(null)
const loadState = ref<'loading' | 'ready' | 'missing' | 'error'>('loading')
const loadError = ref<string | null>(null)

const pending = ref(false)
const animating = ref(false)
const pose = ref<Pose>('idle')
const finale = ref<'none' | 'won' | 'lost'>('none')
const overlay = ref<Overlay>(null)
const sequence = ref(false)
const unlocked = ref<MoveResponse['achievements_unlocked']>([])
const scoreShown = useCountUp(() => (overlay.value === 'won' ? game.value?.score ?? 0 : 0), 1600)

const scanMode = ref(false)
const scanning = ref(false)
const scanPopup = ref<{ letter: string; count: number } | null>(null)
const hintOpen = ref(false)
const flash = ref<{ letter: string; kind: 'good' | 'bad'; n: number } | null>(null)
const laser = ref(false)
const wrongText = ref(false)
const shaking = ref(false)
const wordInput = ref('')

const secondsLeft = ref<number | null>(null)
const timeLeftAtEnd = ref<number | null>(null)
let deadlineLocal = 0
let tick: ReturnType<typeof setInterval> | undefined
let timeUpBusy = false

const pauseOpen = ref(false)
const confirmExit = ref(false)
const confirmAbandon = ref(false)
const tutorialOpen = ref(false)

let flashN = 0
const timers: ReturnType<typeof setTimeout>[] = []
const wait = (ms: number) =>
  new Promise<void>((resolve) => {
    const reduce = document.documentElement.classList.contains('reduce-motion')
    timers.push(setTimeout(resolve, reduce ? Math.min(ms, 60) : ms))
  })

const inProgress = computed(() => game.value?.status === 'in_progress')
const timedOut = computed(() => game.value?.moves?.at(-1)?.action === 'timeout')
const timerText = computed(() => formatTime(secondsLeft.value))

function formatTime(total: number | null): string {
  if (total === null) return ''
  const m = Math.floor(total / 60)
  const s = total % 60
  return `${m}:${String(s).padStart(2, '0')}`
}

function syncTimer(g: GameView | null) {
  if (!g || g.status !== 'in_progress' || g.seconds_left === null || g.seconds_left === undefined) {
    secondsLeft.value = null
    return
  }
  deadlineLocal = Date.now() + g.seconds_left * 1000
  secondsLeft.value = g.seconds_left
}
watch(game, (g) => syncTimer(g))

function onTick() {
  if (secondsLeft.value === null) return
  const left = Math.max(0, Math.ceil((deadlineLocal - Date.now()) / 1000))
  if (left !== secondsLeft.value && left <= 10 && left > 0) sound.click()
  secondsLeft.value = left
  if (left === 0) void onTimeUp()
}

/** The local countdown hit zero: ask the server, which decides and ends the mission. */
async function onTimeUp() {
  if (timeUpBusy || pending.value || !inProgress.value || !game.value) return
  timeUpBusy = true
  secondsLeft.value = null
  try {
    const { game: g } = await api.get<{ game: GameView }>(`/games/${game.value.id}`)
    game.value = g
    if (g.status === 'lost') {
      timeLeftAtEnd.value = 0
      await playLose()
    }
  } catch (err) {
    toast.error(errorText(err))
  } finally {
    timeUpBusy = false
  }
}
const inputLocked = computed(() => !inProgress.value || pending.value || animating.value || overlay.value !== null)
const displayPattern = computed(() => {
  const g = game.value
  if (!g) return []
  return g.status === 'won' && g.secret_word ? g.secret_word.split('') : g.pattern
})
const revealWord = computed(() => {
  const g = game.value
  return g && (g.status === 'lost' || g.status === 'abandoned') ? g.secret_word : null
})
const cleanWord = computed(() => wordInput.value.toUpperCase().replace(/[^A-Z]/g, ''))
const wordValid = computed(() => !!game.value && cleanWord.value.length === game.value.word_length)

const hintReason = computed(() => {
  const g = game.value
  if (!g || g.hint_available) return null
  if (g.hint_used) return t('arena.hint_used')
  if (g.hint_unavailable_reason === 'hint_locked') return t('arena.hint_unlocks', { n: g.hint_min_wrong_guesses - g.wrong_guesses })
  return null
})

/* ---------- loading ---------- */
async function load() {
  loadState.value = 'loading'
  overlay.value = null
  finale.value = 'none'
  unlocked.value = []
  hintOpen.value = false
  scanPopup.value = null
  timeLeftAtEnd.value = null
  try {
    const { game: g } = await api.get<{ game: GameView }>(`/games/${gameId.value}`)
    game.value = g
    hintOpen.value = !!g.hint_text
    if (g.status !== 'in_progress') overlay.value = g.status as Overlay
    loadState.value = 'ready'
    if (!auth.preferences.tutorial_completed) tutorialOpen.value = true
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) loadState.value = 'missing'
    else {
      loadError.value = errorText(err)
      loadState.value = 'error'
    }
  }
}
onMounted(load)
watch(gameId, load)

/* ---------- sending moves ---------- */
async function send(path: string, body?: unknown): Promise<MoveResponse | null> {
  if (pending.value || !game.value) return null
  pending.value = true
  try {
    return await api.post<MoveResponse>(`/games/${game.value.id}/${path}`, body)
  } catch (err) {
    const e = err instanceof ApiError ? err : null
    toast.error(errorText(err))
    if (e?.code === 'letter_locked' || e?.code === 'letter_already_guessed') sound.thud()
    if (e?.code === 'game_over' || e?.code === 'conflict') await load()
    return null
  } finally {
    pending.value = false
  }
}

async function apply(res: MoveResponse) {
  const before = game.value
  if (res.game.status !== 'in_progress') timeLeftAtEnd.value = secondsLeft.value
  game.value = res.game
  if (res.achievements_unlocked.length) unlocked.value = res.achievements_unlocked
  const main = res.events[0]
  if (!main) return
  animating.value = true
  try {
    if (main.action === 'letter' || main.action === 'word') {
      const correct = !!main.result.correct
      if (main.action === 'letter') flash.value = { letter: main.input, kind: correct ? 'good' : 'bad', n: ++flashN }
      if (correct) {
        sound.chime()
        if (before && res.game.station_index > before.station_index) await wait(400)
      } else {
        await wrongGuessFx()
      }
    } else if (main.action === 'scan') {
      sound.blip()
      scanning.value = true
      await wait(1000)
      scanning.value = false
      scanPopup.value = { letter: main.input, count: Number(main.result.count ?? 0) }
      timers.push(setTimeout(() => (scanPopup.value = null), 3500))
    } else if (main.action === 'hint') {
      if (res.ai_warning) {
        toast.error(t(`setup.codes.${res.ai_warning}`))
        await setup.refresh()
        setup.open.value = true
      }
      sound.ping()
      hintOpen.value = true
      if (Number(main.result.life_cost ?? 0) > 0) sound.thud()
    }
    if (res.events.some((e) => e.action === 'sabotage')) {
      sound.laser()
      toast.error(t('arena.sabotage_toast', { letter: res.game.locked_letter ?? '' }))
    }
  } finally {
    animating.value = false
  }
  if (res.game.status === 'won') await playWin()
  else if (res.game.status === 'lost') await playLose()
  else if (res.game.status === 'abandoned') overlay.value = 'abandoned'
}

async function wrongGuessFx() {
  sound.laser()
  laser.value = true
  pose.value = 'hit'
  await wait(250)
  sound.thud()
  wrongText.value = true
  if (auth.preferences.screen_shake) shaking.value = true
  await wait(650)
  laser.value = false
  shaking.value = false
  pose.value = 'idle'
  await wait(150)
  wrongText.value = false
}

async function playWin() {
  sequence.value = true
  pose.value = 'happy'
  sound.fanfare()
  await wait(600)
  if (!sequence.value) return
  finale.value = 'won'
  await wait(2600)
  finishSequence()
}

async function playLose() {
  sequence.value = true
  sound.whoosh()
  finale.value = 'lost'
  await wait(2600)
  finishSequence()
}

function finishSequence() {
  if (!game.value || game.value.status === 'in_progress' || overlay.value) return
  sequence.value = false
  overlay.value = game.value.status as Overlay
  pose.value = 'idle'
  for (const a of unlocked.value) toast.success(`🏆 ${t(`achievements.${a.code}.name`)}`)
}

/* ---------- player actions ---------- */
async function press(letter: string) {
  if (inputLocked.value) return
  sound.click()
  if (scanMode.value) {
    scanMode.value = false
    const res = await send('scan', { letter })
    if (res) await apply(res)
    return
  }
  if (game.value?.locked_letter === letter) {
    toast.error(t('errors.letter_locked'))
    return
  }
  const res = await send('guess-letter', { letter })
  if (res) await apply(res)
}

async function guessWord() {
  if (inputLocked.value || !wordValid.value) return
  const res = await send('guess-word', { word: cleanWord.value })
  if (res) {
    wordInput.value = ''
    await apply(res)
  }
}

function toggleScan() {
  if (inputLocked.value || !game.value?.scan_available) return
  scanMode.value = !scanMode.value
  sound.blip()
}

async function useHint() {
  if (inputLocked.value || !game.value?.hint_available) return
  const res = await send('hint')
  if (res) await apply(res)
}

async function abandon() {
  confirmAbandon.value = false
  pauseOpen.value = false
  const res = await send('abandon')
  if (res) await apply(res)
}

async function playAgain() {
  if (pending.value) return
  pending.value = true
  try {
    const { game: g } = await api.post<{ game: GameView }>('/games')
    if (g.id === gameId.value) await load()
    else await navigateTo(`/game/${g.id}`)
  } catch (err) {
    toast.error(errorText(err))
    if (err instanceof ApiError && err.code === 'guest_limit') await navigateTo('/register')
  } finally {
    pending.value = false
  }
}

async function exitToLobby() {
  confirmExit.value = false
  pauseOpen.value = false
  await navigateTo('/lobby')
}

function toggleSound() {
  void auth.savePreferences({ sound: !auth.preferences.sound }).catch((err) => toast.error(errorText(err)))
}

/* ---------- keyboard + tab close ---------- */
function onKeydown(e: KeyboardEvent) {
  if (e.ctrlKey || e.metaKey || e.altKey) return
  const target = e.target as HTMLElement | null
  if (target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName)) return
  if (tutorialOpen.value || confirmExit.value || confirmAbandon.value) return
  if (e.key === 'Escape') {
    if (sequence.value) finishSequence()
    else pauseOpen.value = !pauseOpen.value
    return
  }
  if (pauseOpen.value) return
  if (/^[a-zA-Z]$/.test(e.key)) {
    e.preventDefault()
    void press(e.key.toUpperCase())
  }
}
function onBeforeUnload(e: BeforeUnloadEvent) {
  if (pending.value) {
    e.preventDefault()
    e.returnValue = ''
  }
}
onMounted(() => {
  tick = setInterval(onTick, 250)
  window.addEventListener('keydown', onKeydown)
  window.addEventListener('beforeunload', onBeforeUnload)
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('beforeunload', onBeforeUnload)
  timers.forEach(clearTimeout)
  clearInterval(tick)
})
</script>

<template>
  <div class="arena" :class="{ shaking }">
    <NuxtErrorBoundary>
      <!-- loading / missing / error -->
      <div v-if="loadState === 'loading'" class="space-y-4">
        <div class="skeleton h-14" />
        <div class="skeleton h-40" />
        <div class="skeleton h-24" />
      </div>
      <div v-else-if="loadState === 'missing'" class="glass mx-auto max-w-md p-8 text-center">
        <CharacterSvg character="purple_phantom" pose="cover" :size="90" class="mx-auto" />
        <h1 class="mt-4 font-display text-2xl font-bold">{{ t('arena.missing_title') }}</h1>
        <p class="mt-2 text-white/70">{{ t('arena.missing_body') }}</p>
        <NuxtLink to="/lobby" class="btn btn-primary mt-6">{{ t('arena.back_lobby') }}</NuxtLink>
      </div>
      <div v-else-if="loadState === 'error'" class="glass mx-auto max-w-md p-8 text-center" role="alert">
        <p>{{ loadError }}</p>
        <button class="btn btn-primary mt-4" @click="load">{{ t('common.retry') }}</button>
      </div>

      <div v-else-if="game" class="space-y-5">
        <!-- top bar -->
        <header class="glass flex flex-wrap items-center gap-x-5 gap-y-2 px-4 py-3">
          <div class="flex items-center gap-2">
            <CharacterSvg :character="game.selected_character" :size="30" :blink="false" />
            <FlagIcon :code="auth.country" size="1rem" />
            <span class="font-semibold">{{ auth.isGuest ? t('arena.guest_label', { name: auth.displayName }) : auth.displayName }}</span>
            <span v-if="auth.user" class="font-mono text-xs text-white/60">{{ auth.user.player_id }}</span>
          </div>
          <ArenaLivesBar :lives="game.lives" :max="game.max_lives" />
          <span
            v-if="secondsLeft !== null"
            class="timer font-display"
            :class="{ low: secondsLeft <= 30, critical: secondsLeft <= 10 }"
            role="timer"
            :aria-label="t('arena.timer_label', { time: timerText })"
          >
            ⏱ {{ timerText }}
          </span>
          <GameResultBadge :status="game.status" />
          <span class="text-sm text-white/70">{{ t('arena.category') }}: <strong class="text-white">{{ game.category }}</strong></span>
          <button class="btn btn-ghost btn-sm ml-auto" :aria-label="t('arena.pause')" @click="pauseOpen = true">⏸ {{ t('arena.menu') }}</button>
        </header>

        <!-- map -->
        <ArenaShipMap
          :station="game.station_index"
          :character="game.selected_character"
          :locked="game.locked_letter"
          :pose="pose"
          :finale="finale"
        />

        <div class="grid gap-5 lg:grid-cols-[1.6fr_1fr]">
          <!-- board + controls -->
          <section class="glass space-y-6 p-5" :aria-label="t('arena.board')">
            <div class="flex items-center justify-between text-xs text-white/60">
              <span>{{ t('arena.letters', { n: game.word_length }) }}</span>
              <span>{{ t('arena.words_english') }}</span>
            </div>
            <ArenaWordBoard
              :pattern="displayPattern"
              :reveal="revealWord"
              :reveal-delay="finale === 'lost' ? 1.2 : 0"
              :scanning="scanning"
            />
            <Transition name="pop">
              <p v-if="scanPopup" class="text-center font-display text-lg text-sky-300" role="status">
                📡 {{ t('arena.scan_result', { letter: scanPopup.letter, n: scanPopup.count }) }}
              </p>
            </Transition>

            <ArenaLetterKeyboard
              :correct="game.correct_letters"
              :wrong="game.wrong_letters"
              :locked="game.locked_letter"
              :disabled="inputLocked"
              :scan-mode="scanMode"
              :flash="flash"
              @press="press"
            />
            <p v-if="scanMode" class="text-center text-sm text-sky-300" role="status">{{ t('arena.scan_pick') }}</p>

            <form class="flex flex-wrap gap-2" novalidate @submit.prevent="guessWord">
              <label for="word-guess" class="sr-only">{{ t('arena.word_guess') }}</label>
              <input
                id="word-guess"
                v-model="wordInput"
                class="neon-input flex-1 uppercase tracking-[0.3em]"
                :maxlength="game.word_length"
                :placeholder="t('arena.word_placeholder', { n: game.word_length })"
                :disabled="inputLocked"
                autocomplete="off"
                autocapitalize="characters"
                spellcheck="false"
              />
              <button type="submit" class="btn btn-primary" :disabled="inputLocked || !wordValid">{{ t('arena.guess_word') }}</button>
            </form>
            <p class="text-xs text-white/50">{{ t('arena.word_rule') }}</p>

            <div class="grid gap-3 sm:grid-cols-2">
              <div>
                <button class="btn btn-ghost w-full" :class="{ 'ring-2 ring-sky-400': scanMode }" :disabled="inputLocked || !game.scan_available" :aria-pressed="scanMode" @click="toggleScan">
                  📡 {{ scanMode ? t('arena.scan_cancel') : t('arena.scan') }}
                </button>
                <p class="mt-1 text-center text-xs text-white/55">
                  {{ game.scan_used ? t('arena.scan_used', { letter: game.scan_letter, n: game.scan_count ?? 0 }) : t('arena.scan_info') }}
                </p>
              </div>
              <div>
                <button class="btn btn-ghost w-full" :disabled="inputLocked || !game.hint_available" @click="useHint">
                  💡 {{ t('arena.hint') }}
                </button>
                <p class="mt-1 text-center text-xs text-white/55">{{ hintReason ?? t('arena.hint_info') }}</p>
              </div>
            </div>
          </section>

          <!-- side panel -->
          <aside class="space-y-5">
            <div class="glass flex items-center gap-4 p-4">
              <div :class="{ 'anim-breathe': pose === 'idle' }">
                <CharacterSvg :character="game.selected_character" :pose="pose" :size="96" />
              </div>
              <div class="text-sm">
                <p class="font-semibold">{{ t('arena.station_label') }}: {{ t(`stations.${STATIONS[game.station_index]}`) }}</p>
                <p class="mt-1 text-white/70">{{ t('arena.instructions') }}</p>
              </div>
            </div>

            <div class="glass p-4">
              <h2 class="mb-2 text-xs font-semibold uppercase tracking-widest text-white/60">🛰 {{ t('arena.host') }}</h2>
              <Transition name="holo">
                <p v-if="hintOpen && game.hint_text" class="holo rounded-xl p-3 text-sky-100">💡 {{ game.hint_text }}</p>
                <p v-else class="text-sm text-white/70">{{ t('arena.host_idle', { category: game.category }) }}</p>
              </Transition>
              <p v-if="game.locked_letter" class="mt-3 rounded-lg border border-rose-400/50 bg-rose-500/15 p-2 text-sm text-rose-100">
                🚨 {{ t('arena.locked_info', { letter: game.locked_letter }) }}
              </p>
            </div>

            <div class="glass p-4"><ArenaMoveLog :moves="game.moves ?? []" /></div>
          </aside>
        </div>

        <!-- wrong guess effects -->
        <div v-if="laser" class="laser-beam" aria-hidden="true" />
        <div v-if="wrongText" class="wrong-text font-display" role="status">{{ t('arena.wrong') }}</div>

        <!-- win / lose sequence -->
        <ConfettiBurst v-if="finale === 'won' || overlay === 'won'" />
        <div v-if="sequence" class="fixed bottom-6 left-1/2 z-[70] -translate-x-1/2">
          <button class="btn btn-ghost" @click="finishSequence">{{ t('arena.skip_animation') }} ⏭</button>
        </div>

        <Transition name="slam">
          <div v-if="overlay" class="fixed inset-0 z-[75] flex items-center justify-center bg-black/70 p-4">
            <div class="glass w-full max-w-md p-6 text-center" role="dialog" aria-modal="true" aria-labelledby="result-title">
              <h2 id="result-title" class="font-display text-4xl font-black" :class="overlay === 'won' ? 'text-emerald-300 neon-text' : overlay === 'lost' ? 'glitch text-rose-400' : 'text-slate-200'">
                {{ t(`arena.result_${overlay}`) }}
              </h2>
              <p v-if="overlay === 'lost' && timedOut" class="mt-1 font-display text-amber-200">⏱ {{ t('arena.time_up') }}</p>
              <p v-if="overlay === 'won'" class="mt-1 text-emerald-200">{{ t('arena.correct') }}</p>
              <p class="mt-4 text-sm text-white/70">{{ t('arena.secret_was') }}</p>
              <p class="font-display text-3xl tracking-[0.3em]">{{ game.secret_word }}</p>
              <div class="mt-4 grid grid-cols-2 gap-3 text-sm">
                <div class="rounded-xl bg-white/5 p-3">{{ t('arena.lives_left') }}<br /><strong class="text-xl">{{ game.lives }}</strong></div>
                <div class="rounded-xl bg-white/5 p-3">{{ t('arena.score') }}<br /><strong class="text-xl">{{ overlay === 'won' ? scoreShown : 0 }}</strong></div>
              </div>
              <p v-if="overlay === 'won' && timeLeftAtEnd !== null" class="mt-2 text-xs text-emerald-200">
                {{ t('arena.time_bonus', { time: formatTime(timeLeftAtEnd), per: game.time_bonus_per_second }) }}
              </p>
              <div v-if="unlocked.length" class="mt-4 flex flex-wrap justify-center gap-2">
                <span v-for="a in unlocked" :key="a.code" class="badge rounded-full border border-yellow-300/60 bg-yellow-300/15 px-3 py-1 text-xs">
                  🏆 {{ t(`achievements.${a.code}.name`) }}
                </span>
              </div>
              <p v-if="auth.isGuest" class="mt-4 text-sm text-amber-200">
                {{ t('guest.achievements_locked') }} <NuxtLink to="/register" class="underline">{{ t('nav.create_account') }}</NuxtLink>
              </p>
              <div class="mt-6 flex flex-wrap justify-center gap-3">
                <NuxtLink v-if="auth.isGuest" to="/register" class="btn btn-primary anim-pulse">🚀 {{ t('arena.guest_play_again') }}</NuxtLink>
                <button v-else v-ripple class="btn btn-primary anim-pulse" :disabled="pending" @click="playAgain">▶ {{ t('arena.play_again') }}</button>
                <NuxtLink to="/lobby" class="btn btn-ghost">{{ t('arena.back_lobby') }}</NuxtLink>
                <NuxtLink :to="`/history/${game.id}`" class="btn btn-ghost">{{ t('arena.view_moves') }}</NuxtLink>
              </div>
            </div>
          </div>
        </Transition>
      </div>

      <template #error="{ clearError }">
        <div class="glass mx-auto max-w-md p-8 text-center" role="alert">
          <p class="font-semibold">{{ t('arena.crash_title') }}</p>
          <p class="mt-2 text-sm text-white/70">{{ t('arena.crash_body') }}</p>
          <button class="btn btn-primary mt-5" @click="() => { clearError(); load() }">{{ t('common.retry') }}</button>
        </div>
      </template>
    </NuxtErrorBoundary>

    <!-- pause menu -->
    <Teleport to="body">
      <div v-if="pauseOpen" class="fixed inset-0 z-[78] flex items-center justify-center bg-black/70 p-4" @click.self="pauseOpen = false">
        <div class="glass w-full max-w-sm space-y-3 p-6" role="dialog" aria-modal="true" aria-labelledby="pause-title">
          <h2 id="pause-title" class="font-display text-2xl font-bold neon-text">{{ t('arena.paused') }}</h2>
          <p v-if="secondsLeft !== null" class="text-sm text-amber-200">⏱ {{ timerText }} · {{ t('arena.timer_runs') }}</p>
          <button class="btn btn-primary w-full" @click="pauseOpen = false">▶ {{ t('arena.resume') }}</button>
          <button class="btn btn-ghost w-full" @click="toggleSound">{{ auth.preferences.sound ? '🔊' : '🔇' }} {{ t('settings.sound') }}</button>
          <button class="btn btn-ghost w-full" @click="tutorialOpen = true; pauseOpen = false">❓ {{ t('arena.how_to_play') }}</button>
          <button class="btn btn-ghost w-full" @click="confirmExit = true">🚪 {{ t('arena.exit') }}</button>
          <button v-if="inProgress" class="btn btn-danger w-full" @click="confirmAbandon = true">⏏ {{ t('arena.abandon') }}</button>
        </div>
      </div>
    </Teleport>

    <ConfirmModal v-model="confirmExit" :title="t('arena.exit')" :body="t('arena.exit_body')" :confirm-text="t('arena.exit')" @confirm="exitToLobby" />
    <ConfirmModal
      v-model="confirmAbandon"
      :title="t('lobby.abandon_title')"
      :body="t('lobby.abandon_body')"
      :confirm-text="t('lobby.abandon_confirm')"
      danger
      :busy="pending"
      @confirm="abandon"
    />
    <TutorialModal v-model="tutorialOpen" />
  </div>
</template>

<style scoped>
.timer {
  border-radius: 999px;
  padding: 0.2rem 0.75rem;
  border: 1px solid rgba(61, 214, 255, 0.5);
  background: rgba(61, 214, 255, 0.12);
  font-weight: 800;
  font-variant-numeric: tabular-nums;
}
.timer.low {
  border-color: #ffd34d;
  background: rgba(255, 211, 77, 0.15);
  color: #ffe580;
}
.timer.critical {
  border-color: #ff3d6e;
  background: rgba(255, 61, 110, 0.2);
  color: #ffb3c5;
  animation: timer-pulse 1s ease-in-out infinite;
}
@keyframes timer-pulse {
  50% { box-shadow: 0 0 18px rgba(255, 61, 110, 0.9); }
}
.arena.shaking {
  animation: shake 0.45s ease;
}
.laser-beam {
  position: fixed;
  top: 38%;
  left: 0;
  z-index: 65;
  height: 5px;
  width: 100vw;
  background: linear-gradient(90deg, transparent, #ff3d6e 30%, #fff 50%, #ff3d6e 70%, transparent);
  box-shadow: 0 0 24px #ff3d6e, 0 0 60px rgba(255, 61, 110, 0.7);
  animation: beam 0.55s ease-out forwards;
  pointer-events: none;
}
@keyframes beam {
  0% { transform: scaleX(0); transform-origin: left; opacity: 1; }
  50% { transform: scaleX(1); opacity: 1; }
  100% { transform: scaleX(1); opacity: 0; }
}
.wrong-text {
  position: fixed;
  top: 30%;
  left: 50%;
  z-index: 66;
  transform: translateX(-50%);
  font-size: clamp(2rem, 6vw, 4rem);
  font-weight: 900;
  color: #ff3d6e;
  text-shadow: 0 0 18px rgba(255, 61, 110, 0.9);
  animation: wrong-pop 0.9s ease forwards;
  pointer-events: none;
}
@keyframes wrong-pop {
  0% { transform: translateX(-50%) scale(2); opacity: 0; }
  25% { transform: translateX(-50%) scale(1); opacity: 1; }
  80% { opacity: 1; }
  100% { opacity: 0; transform: translateX(-50%) translateY(-20px); }
}
.holo {
  background: linear-gradient(135deg, rgba(61, 214, 255, 0.18), rgba(177, 92, 255, 0.18));
  border: 1px solid rgba(61, 214, 255, 0.5);
  box-shadow: 0 0 18px rgba(61, 214, 255, 0.35);
}
.holo-enter-active {
  animation: unfold 0.5s ease;
}
@keyframes unfold {
  from { transform: scaleY(0); opacity: 0; transform-origin: top; }
  to { transform: scaleY(1); opacity: 1; }
}
.pop-enter-active {
  animation: bounce-in 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
}
@keyframes bounce-in {
  from { transform: scale(0.5); opacity: 0; }
  to { transform: scale(1); opacity: 1; }
}
.slam-enter-active > div {
  animation: slam 0.45s cubic-bezier(0.34, 1.56, 0.64, 1);
}
@keyframes slam {
  from { transform: scale(1.8); opacity: 0; }
  to { transform: scale(1); opacity: 1; }
}
.glitch {
  position: relative;
  animation: glitch 1.2s steps(2) 2;
}
@keyframes glitch {
  0% { transform: translate(0); text-shadow: 2px 0 #3dd6ff, -2px 0 #ff3d6e; }
  25% { transform: translate(-3px, 1px); }
  50% { transform: translate(3px, -1px); text-shadow: -2px 0 #3dd6ff, 2px 0 #ff3d6e; }
  75% { transform: translate(-1px, 2px); }
  100% { transform: translate(0); }
}
.badge {
  animation: bounce-in 0.5s cubic-bezier(0.34, 1.56, 0.64, 1);
}
</style>
