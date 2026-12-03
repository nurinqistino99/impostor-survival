<script setup lang="ts">
import type { LeaderboardResponse } from '~/types/api'
import { useAuthStore } from '~/stores/auth'
import { useToastStore } from '~/stores/toast'
import { TAGLINES, taglineFor } from '~/utils/constants'

definePageMeta({ access: 'public' })

const { t, locale } = useI18n()
const auth = useAuthStore()
const toast = useToastStore()
const api = useApi()
const errorText = useErrorText()

const typed = ref('')
const choices = ref(false)
const guestBusy = ref(false)
const top = ref<LeaderboardResponse['podium']>([])

useHead({
  meta: [
    { property: 'og:description', content: `${TAGLINES.primary} ${TAGLINES.secondary}` },
  ],
})

let timer: ReturnType<typeof setInterval> | undefined
function typeTagline() {
  clearInterval(timer)
  const text = taglineFor(locale.value)
  if (document.documentElement.classList.contains('reduce-motion')) {
    typed.value = text
    return
  }
  typed.value = ''
  let i = 0
  timer = setInterval(() => {
    typed.value = text.slice(0, ++i)
    if (i >= text.length) clearInterval(timer)
  }, 55)
}

onMounted(async () => {
  typeTagline()
  try {
    const data = await api.get<LeaderboardResponse>('/leaderboard', { page: 1, page_size: 3 })
    top.value = data.podium
  } catch {
    top.value = []
  }
})
watch(locale, typeTagline)
onBeforeUnmount(() => clearInterval(timer))

async function playNow() {
  if (auth.isPlayer) return navigateTo('/lobby')
  choices.value = !choices.value
}

async function playGuest() {
  guestBusy.value = true
  try {
    await auth.startGuest()
    await navigateTo('/lobby')
  } catch (err) {
    toast.error(errorText(err))
  } finally {
    guestBusy.value = false
  }
}
</script>

<template>
  <div class="space-y-24">
    <section class="grid items-center gap-10 pt-6 md:grid-cols-2">
      <div>
        <h1 class="font-display text-4xl font-black leading-tight tracking-wider sm:text-6xl">
          <span class="neon-text">IMPOSTOR</span><br />SURVIVAL
        </h1>
        <p class="mt-4 min-h-[2rem] font-display text-xl text-fuchsia-200 sm:text-2xl" :aria-label="taglineFor(locale)">
          <span aria-hidden="true">{{ typed }}</span><span class="caret" aria-hidden="true">▌</span>
        </p>
        <p class="mt-2 text-white/70">{{ locale === 'ms' ? t('landing.secondary') : TAGLINES.secondary }}</p>

        <div class="mt-8 flex flex-wrap items-center gap-4">
          <button v-ripple class="btn btn-primary anim-pulse px-10 py-4 text-lg" :aria-expanded="choices" @click="playNow">
            ▶ {{ t('landing.play_now') }}
          </button>
          <NuxtLink to="/leaderboard" class="btn btn-ghost">🏆 {{ t('nav.leaderboard') }}</NuxtLink>
        </div>
        <Transition name="drop">
          <div v-if="choices" class="mt-4 flex flex-wrap gap-3">
            <NuxtLink to="/login" class="btn btn-ghost">{{ t('nav.login') }}</NuxtLink>
            <NuxtLink to="/register" class="btn btn-ghost">{{ t('nav.register') }}</NuxtLink>
            <button class="btn btn-ghost" :disabled="guestBusy" @click="playGuest">
              {{ guestBusy ? t('common.working') : t('auth.play_guest') }}
            </button>
          </div>
        </Transition>
        <p class="mt-4 text-xs text-white/50">{{ t('landing.words_english') }}</p>
      </div>
      <div class="flex flex-col items-center gap-6">
        <div class="anim-float"><CharacterSvg character="purple_phantom" pose="wave" :size="170" /></div>
        <LandingDemo class="w-full max-w-md" />
      </div>
    </section>

    <section v-reveal>
      <h2 class="mb-8 text-center font-display text-2xl font-bold neon-text">{{ t('landing.how_title') }}</h2>
      <ol class="grid gap-5 md:grid-cols-3">
        <li v-for="n in 3" :key="n" class="glass p-6">
          <span class="font-display text-4xl font-black text-fuchsia-400">{{ n }}</span>
          <h3 class="mt-2 text-lg font-bold">{{ t(`landing.step${n}_title`) }}</h3>
          <p class="mt-1 text-sm text-white/70">{{ t(`landing.step${n}_body`) }}</p>
        </li>
      </ol>
    </section>

    <section v-if="top.length" v-reveal>
      <h2 class="mb-6 text-center font-display text-2xl font-bold neon-text">{{ t('landing.top3') }}</h2>
      <div class="grid gap-4 sm:grid-cols-3">
        <div v-for="row in top" :key="row.player_id" class="glass flex items-center gap-4 p-4">
          <span class="font-display text-3xl font-black" :class="['text-yellow-300', 'text-slate-200', 'text-orange-300'][row.rank - 1]">#{{ row.rank }}</span>
          <CharacterSvg :character="row.selected_character" :size="48" />
          <div class="min-w-0">
            <p class="flex items-center gap-2 truncate font-semibold"><FlagIcon :code="row.country_code" size="0.9rem" /> {{ row.username }}</p>
            <p class="text-xs text-white/60">{{ row.total_score.toLocaleString() }} {{ t('common.points') }}</p>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.caret {
  animation: blink-caret 1s step-end infinite;
  color: #3dd6ff;
}
.drop-enter-active {
  transition: opacity 0.25s, transform 0.25s;
}
.drop-enter-from {
  opacity: 0;
  transform: translateY(-8px);
}
</style>
