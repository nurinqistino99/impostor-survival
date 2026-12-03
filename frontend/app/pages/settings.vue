<script setup lang="ts">
import type { Preferences } from '~/types/api'
import { useAuthStore } from '~/stores/auth'
import { useToastStore } from '~/stores/toast'
import { validateConfirm, validatePassword, validateUsername } from '~/utils/validation'

definePageMeta({ access: 'player' })

type Tab = 'identity' | 'security' | 'audio' | 'danger'

const { t, locale, locales, setLocale } = useI18n()
useHead({ title: () => t('settings.title') })
const auth = useAuthStore()
const toast = useToastStore()
const api = useApi()
const errorText = useErrorText()
const sound = useSound()

const tab = ref<Tab>('identity')
const setup = useSetup()
onMounted(() => void setup.refresh())
const tutorialOpen = ref(false)
const tabs: Tab[] = ['identity', 'security', 'audio', 'danger']
const flash = ref(0)

function saved() {
  flash.value++
  sound.ping()
  toast.success(t('common.saved'))
}

/* ---------- identity ---------- */
const username = ref(auth.user?.username ?? '')
const usernameState = ref<{ checking: boolean; available: boolean | null; message: string | null }>({ checking: false, available: null, message: null })
const character = ref(auth.character)
const country = ref<string | null>(auth.country)
const identityBusy = ref(false)
let debounce: ReturnType<typeof setTimeout> | undefined

const usernameDirty = computed(() => !!auth.user && username.value.trim() !== auth.user.username)
const lookDirty = computed(() => character.value !== auth.character || country.value !== auth.country)

watch(username, (value) => {
  clearTimeout(debounce)
  usernameState.value = { checking: false, available: null, message: null }
  if (!usernameDirty.value) return
  const invalid = validateUsername(value)
  if (invalid) {
    usernameState.value = { checking: false, available: false, message: t(invalid) }
    return
  }
  usernameState.value.checking = true
  debounce = setTimeout(async () => {
    try {
      const res = await api.get<{ available: boolean; code: string | null }>('/users/username-available', { name: value.trim() })
      usernameState.value = {
        checking: false,
        available: res.available,
        message: res.available ? t('settings.username_free') : t(`errors.${res.code ?? 'username_taken'}`),
      }
    } catch (err) {
      usernameState.value = { checking: false, available: null, message: errorText(err) }
    }
  }, 450)
})

async function saveUsername() {
  if (!usernameDirty.value || identityBusy.value) return
  identityBusy.value = true
  try {
    const data = await api.patch<{ user: NonNullable<typeof auth.user> }>('/users/me/username', { username: username.value.trim() })
    auth.setUser(data.user)
    usernameState.value = { checking: false, available: null, message: null }
    saved()
  } catch (err) {
    toast.error(errorText(err))
  } finally {
    identityBusy.value = false
  }
}

async function saveLook() {
  if (!lookDirty.value || identityBusy.value) return
  identityBusy.value = true
  try {
    if (character.value !== auth.character) await auth.setCharacter(character.value)
    if (country.value !== auth.country) await auth.setCountry(country.value)
    saved()
  } catch (err) {
    toast.error(errorText(err))
  } finally {
    identityBusy.value = false
  }
}

function resetIdentity() {
  username.value = auth.user?.username ?? ''
  character.value = auth.character
  country.value = auth.country
}

/* ---------- security ---------- */
const pw = reactive({ current: '', next: '', confirm: '' })
const pwErrors = reactive<{ next: string | null; confirm: string | null }>({ next: null, confirm: null })
const securityBusy = ref(false)

async function changePassword() {
  if (securityBusy.value) return
  const n = validatePassword(pw.next)
  const c = validateConfirm(pw.next, pw.confirm)
  pwErrors.next = n ? t(n) : pw.next === pw.current ? t('errors.password_reused') : null
  pwErrors.confirm = c ? t(c) : null
  if (pwErrors.next || pwErrors.confirm || !pw.current) return
  securityBusy.value = true
  try {
    await api.patch('/users/me/password', { current_password: pw.current, new_password: pw.next, confirm_password: pw.confirm })
    pw.current = pw.next = pw.confirm = ''
    saved()
  } catch (err) {
    toast.error(errorText(err))
  } finally {
    securityBusy.value = false
  }
}

async function logoutOthers() {
  securityBusy.value = true
  try {
    const res = await api.post<{ revoked: number }>('/auth/logout-all', {})
    toast.success(t('settings.logged_out_others', { n: res.revoked }))
  } catch (err) {
    toast.error(errorText(err))
  } finally {
    securityBusy.value = false
  }
}

/* ---------- audio & effects ---------- */
const prefs = reactive<Preferences>({ ...auth.preferences })
const audioBusy = ref(false)
const motionChoice = computed({
  get: () => (prefs.reduce_motion === null ? 'system' : prefs.reduce_motion ? 'on' : 'off'),
  set: (v: string) => (prefs.reduce_motion = v === 'system' ? null : v === 'on'),
})
const audioDirty = computed(() => {
  const p = auth.preferences
  return (
    p.sound !== prefs.sound ||
    p.volume !== prefs.volume ||
    p.particles !== prefs.particles ||
    p.screen_shake !== prefs.screen_shake ||
    p.reduce_motion !== prefs.reduce_motion
  )
})

async function saveAudio() {
  audioBusy.value = true
  try {
    await auth.savePreferences({
      sound: prefs.sound,
      volume: prefs.volume,
      particles: prefs.particles,
      screen_shake: prefs.screen_shake,
      reduce_motion: prefs.reduce_motion,
    })
    saved()
  } catch (err) {
    toast.error(errorText(err))
  } finally {
    audioBusy.value = false
  }
}
function resetAudio() {
  Object.assign(prefs, auth.preferences)
}
function testLaser() {
  if (!prefs.sound) {
    toast.info(t('settings.sound_off_hint'))
    return
  }
  sound.laser({ sound: true, volume: prefs.volume })
}

async function changeLanguage(e: Event) {
  const code = (e.target as HTMLSelectElement).value as 'en' | 'ms'
  try {
    await setLocale(code)
    await auth.savePreferences({ language: code })
    saved()
  } catch (err) {
    toast.error(errorText(err))
  }
}

/* ---------- danger zone ---------- */
const del = reactive({ password: '', username: '' })
const confirmDelete = ref(false)
const deleteBusy = ref(false)
const canDelete = computed(() => !!del.password && !!auth.user && del.username === auth.user.username)

async function deleteAccount() {
  deleteBusy.value = true
  try {
    await api.del('/users/me', { password: del.password, confirm_username: del.username })
    confirmDelete.value = false
    auth.clear()
    toast.info(t('settings.deleted'))
    await navigateTo('/')
  } catch (err) {
    confirmDelete.value = false
    toast.error(errorText(err))
  } finally {
    deleteBusy.value = false
  }
}

const anyDirty = computed(() => usernameDirty.value || lookDirty.value || audioDirty.value)
</script>

<template>
  <div class="space-y-6">
    <header class="flex flex-wrap items-center justify-between gap-3">
      <h1 class="font-display text-3xl font-bold neon-text">{{ t('settings.title') }}</h1>
      <span v-if="anyDirty" class="rounded-full border border-amber-300/50 bg-amber-300/10 px-3 py-1 text-xs text-amber-200" aria-live="polite">
        ● {{ t('settings.unsaved') }}
      </span>
    </header>

    <CrewIdCard :flash="flash" />

    <section v-if="setup.status.value?.desktop" class="glass flex flex-wrap items-center gap-4 p-4" :aria-label="t('setup.card_title')">
      <div class="flex-1 text-sm">
        <p class="font-display font-bold">⚙ {{ t('setup.card_title') }}</p>
        <p class="text-white/70">
          {{ t('setup.card_key', { hint: setup.status.value?.key_hint ?? '—', model: setup.status.value?.model ?? '' }) }}
          · {{ setup.status.value?.reset_enabled ? t('setup.card_email_on', { email: setup.status.value?.email ?? '' }) : t('setup.card_email_off') }}
        </p>
      </div>
      <button class="btn btn-ghost btn-sm" @click="setup.open.value = true">{{ t('setup.card_button') }}</button>
    </section>

    <div class="grid gap-6 md:grid-cols-[220px_1fr]">
      <div class="flex gap-2 overflow-x-auto md:flex-col" role="tablist" :aria-label="t('settings.title')">
        <button
          v-for="name in tabs"
          :id="`tab-${name}`"
          :key="name"
          role="tab"
          :aria-selected="tab === name"
          :aria-controls="`panel-${name}`"
          class="shrink-0 rounded-xl px-4 py-3 text-left text-sm font-semibold transition"
          :class="tab === name ? 'bg-fuchsia-500/25 text-white shadow-[0_0_18px_rgba(177,92,255,0.45)]' : 'text-white/70 hover:bg-white/5'"
          @click="tab = name"
        >
          {{ t(`settings.tabs.${name}`) }}
        </button>
      </div>

      <Transition name="slide" mode="out-in">
        <section :id="`panel-${tab}`" :key="tab" class="glass space-y-6 p-6" role="tabpanel" :aria-labelledby="`tab-${tab}`">
          <!-- IDENTITY -->
          <template v-if="tab === 'identity'">
            <div v-if="auth.user" class="space-y-3">
              <h2 class="font-display text-lg font-bold">{{ t('settings.username') }}</h2>
              <TextField v-model="username" :label="t('auth.username')" :maxlength="20" autocomplete="username" />
              <p class="text-xs" :class="usernameState.available ? 'text-emerald-300' : 'text-rose-300'" aria-live="polite">
                {{ usernameState.checking ? t('settings.checking') : usernameState.message }}
              </p>
              <p class="text-xs text-white/50">{{ t('settings.username_limit') }}</p>
              <div class="flex gap-2">
                <button class="btn btn-primary btn-sm" :disabled="!usernameDirty || identityBusy || usernameState.available === false" @click="saveUsername">{{ t('common.save') }}</button>
                <button class="btn btn-ghost btn-sm" :disabled="!usernameDirty" @click="username = auth.user.username">{{ t('common.reset') }}</button>
              </div>
            </div>
            <div v-else class="rounded-xl border border-amber-300/40 bg-amber-300/10 p-3 text-sm">{{ t('guest.save_progress') }}</div>

            <div class="space-y-4">
              <h2 class="font-display text-lg font-bold">{{ t('characters.choose') }}</h2>
              <div class="flex justify-center"><div class="anim-float"><CharacterSvg :key="character" :character="character" pose="happy" :size="120" /></div></div>
              <CharacterPicker v-model="character" />
              <h2 class="font-display text-lg font-bold">{{ t('flags.title') }}</h2>
              <FlagPicker v-model="country" />
              <div class="flex gap-2">
                <button class="btn btn-primary btn-sm" :disabled="!lookDirty || identityBusy" @click="saveLook">{{ t('common.save') }}</button>
                <button class="btn btn-ghost btn-sm" :disabled="!lookDirty" @click="resetIdentity">{{ t('common.reset') }}</button>
              </div>
            </div>
          </template>

          <!-- SECURITY -->
          <template v-else-if="tab === 'security'">
            <LockedCard v-if="!auth.isUser" />
            <template v-else>
              <form class="space-y-4" novalidate @submit.prevent="changePassword">
                <h2 class="font-display text-lg font-bold">{{ t('settings.change_password') }}</h2>
                <PasswordInput v-model="pw.current" :label="t('settings.current_code')" autocomplete="current-password" required />
                <div>
                  <PasswordInput v-model="pw.next" :label="t('auth.new_code')" autocomplete="new-password" :error="pwErrors.next" required />
                  <StrengthMeter :password="pw.next" />
                </div>
                <PasswordInput v-model="pw.confirm" :label="t('auth.confirm_code')" autocomplete="new-password" :error="pwErrors.confirm" required />
                <button type="submit" class="btn btn-primary" :disabled="securityBusy || !pw.current || !pw.next">{{ t('settings.change_password') }}</button>
              </form>
              <div class="border-t border-white/10 pt-5">
                <h2 class="font-display text-lg font-bold">{{ t('settings.devices') }}</h2>
                <p class="mb-3 text-sm text-white/70">{{ t('settings.devices_body') }}</p>
                <button class="btn btn-ghost" :disabled="securityBusy" @click="logoutOthers">{{ t('settings.logout_others') }}</button>
              </div>
            </template>
          </template>

          <!-- AUDIO & EFFECTS -->
          <template v-else-if="tab === 'audio'">
            <h2 class="font-display text-lg font-bold">{{ t('settings.tabs.audio') }}</h2>
            <SpringToggle v-model="prefs.sound" :label="t('settings.sound')" :description="t('settings.sound_desc')" />
            <div>
              <label for="volume" class="field-label">{{ t('settings.volume') }}: {{ prefs.volume }}</label>
              <input id="volume" v-model.number="prefs.volume" type="range" min="0" max="100" class="w-full accent-fuchsia-500" :disabled="!prefs.sound" />
            </div>
            <div class="flex flex-wrap gap-2">
              <button class="btn btn-ghost btn-sm" @click="testLaser">⚡ {{ t('settings.test_laser') }}</button>
              <button class="btn btn-ghost btn-sm" @click="tutorialOpen = true">❓ {{ t('settings.replay_tutorial') }}</button>
            </div>
            <SpringToggle v-model="prefs.particles" :label="t('settings.particles')" />
            <SpringToggle v-model="prefs.screen_shake" :label="t('settings.shake')" />
            <div>
              <label for="motion" class="field-label">{{ t('settings.reduce_motion') }}</label>
              <select id="motion" v-model="motionChoice" class="neon-input">
                <option value="system">{{ t('settings.motion_system') }}</option>
                <option value="on">{{ t('settings.motion_on') }}</option>
                <option value="off">{{ t('settings.motion_off') }}</option>
              </select>
            </div>
            <div>
              <label for="lang" class="field-label">{{ t('nav.language') }}</label>
              <select id="lang" :value="locale" class="neon-input" @change="changeLanguage">
                <option v-for="l in locales" :key="l.code" :value="l.code">{{ l.name }}</option>
              </select>
              <p class="mt-1 text-xs text-white/50">{{ t('landing.words_english') }}</p>
            </div>
            <div class="flex gap-2">
              <button class="btn btn-primary btn-sm" :disabled="!audioDirty || audioBusy" @click="saveAudio">{{ t('common.save') }}</button>
              <button class="btn btn-ghost btn-sm" :disabled="!audioDirty" @click="resetAudio">{{ t('common.reset') }}</button>
            </div>
          </template>

          <!-- DANGER ZONE -->
          <template v-else>
            <LockedCard v-if="!auth.isUser" />
            <div v-else class="space-y-4 rounded-2xl border border-rose-500/50 bg-rose-500/5 p-5">
              <h2 class="font-display text-lg font-bold text-rose-300">{{ t('settings.delete_title') }}</h2>
              <p class="text-sm text-white/80">{{ t('settings.delete_body') }}</p>
              <PasswordInput v-model="del.password" :label="t('settings.current_code')" autocomplete="current-password" required />
              <TextField v-model="del.username" :label="t('settings.type_username', { name: auth.user?.username ?? '' })" autocomplete="off" />
              <button class="btn btn-danger" :disabled="!canDelete || deleteBusy" @click="confirmDelete = true">{{ t('settings.delete_button') }}</button>
            </div>
          </template>
        </section>
      </Transition>
    </div>

    <TutorialModal v-model="tutorialOpen" />
    <ConfirmModal
      v-model="confirmDelete"
      :title="t('settings.delete_final_title')"
      :body="t('settings.delete_final_body')"
      :confirm-text="t('settings.delete_button')"
      danger
      :busy="deleteBusy"
      @confirm="deleteAccount"
    />
  </div>
</template>

<style scoped>
.slide-enter-active,
.slide-leave-active {
  transition: opacity 0.22s ease, transform 0.22s ease;
}
.slide-enter-from {
  opacity: 0;
  transform: translateX(24px);
}
.slide-leave-to {
  opacity: 0;
  transform: translateX(-24px);
}
</style>
