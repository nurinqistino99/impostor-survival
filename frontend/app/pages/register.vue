<script setup lang="ts">
import type { UserProfile } from '~/types/api'
import { validateConfirm, validateEmail, validatePassword, validateUsername } from '~/utils/validation'

definePageMeta({ layout: 'auth', access: 'auth-page' })

const { t } = useI18n()
useHead({ title: () => t('auth.register_title') })
const api = useApi()
const { alert, auth, errorText, mascot, guestBusy, playGuest, toast } = useAuthForm()

const step = ref<1 | 2 | 3>(1)
const form = reactive({ username: '', email: '', password: '', confirm: '' })
const errors = reactive<Record<'username' | 'email' | 'password' | 'confirm', string | null>>({
  username: null,
  email: null,
  password: null,
  confirm: null,
})
const pending = ref(false)
const character = ref(auth.character)
const country = ref<string | null>(auth.country)

function validate(): boolean {
  const u = validateUsername(form.username)
  const e = validateEmail(form.email)
  const p = validatePassword(form.password)
  const c = validateConfirm(form.password, form.confirm)
  errors.username = u ? t(u) : null
  errors.email = e ? t(e) : null
  errors.password = p ? t(p) : null
  errors.confirm = c ? t(c) : null
  return !(u || e || p || c)
}

async function submit() {
  if (pending.value || !validate()) return
  pending.value = true
  alert.value = null
  try {
    const { user } = await api.post<{ user: UserProfile }>('/auth/register', {
      username: form.username.trim(),
      email: form.email.trim(),
      password: form.password,
      confirm_password: form.confirm,
    })
    form.password = ''
    form.confirm = ''
    auth.setUser(user)
    character.value = user.selected_character
    country.value = user.country_code
    mascot.mood.value = 'happy'
    step.value = 2
  } catch (err) {
    mascot.fail()
    alert.value = errorText(err)
  } finally {
    pending.value = false
  }
}

async function saveLook() {
  pending.value = true
  try {
    if (character.value !== auth.character) await auth.setCharacter(character.value)
    if (country.value !== auth.country) await auth.setCountry(country.value)
    step.value = 3
  } catch (err) {
    toast.error(errorText(err))
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <div>
    <ol class="mb-5 flex gap-2" :aria-label="t('auth.steps')">
      <li v-for="n in 3" :key="n" class="h-1.5 flex-1 rounded-full" :class="n <= step ? 'bg-fuchsia-400' : 'bg-white/10'" :aria-current="n === step ? 'step' : undefined">
        <span class="sr-only">{{ t('auth.step_n', { n }) }}</span>
      </li>
    </ol>

    <form v-if="step === 1" novalidate class="space-y-4" @submit.prevent="submit">
      <h1 class="font-display text-2xl font-bold neon-text">{{ t('auth.register_title') }}</h1>
      <TextField v-model="form.username" :label="t('auth.username')" autocomplete="username" icon="👤" :maxlength="20" :error="errors.username" :hint="t('validation.username')" required />
      <TextField v-model="form.email" :label="t('auth.email')" type="email" autocomplete="email" icon="✉" :error="errors.email" required />
      <div>
        <PasswordInput v-model="form.password" :label="t('auth.access_code')" autocomplete="new-password" :error="errors.password" cover-eyes required />
        <StrengthMeter :password="form.password" />
      </div>
      <PasswordInput v-model="form.confirm" :label="t('auth.confirm_code')" autocomplete="new-password" :error="errors.confirm" cover-eyes required />
      <button v-ripple type="submit" class="btn btn-primary w-full py-3" :disabled="pending">
        {{ pending ? t('auth.creating') : t('auth.register_button') }}
      </button>
      <p class="text-center text-sm text-white/70">
        {{ t('auth.have_account') }}
        <NuxtLink to="/login" class="text-fuchsia-300 hover:underline">{{ t('auth.login_title') }}</NuxtLink>
      </p>
      <div class="border-t border-white/10 pt-4 text-center">
        <button v-if="!auth.isGuest" type="button" class="btn btn-ghost btn-sm" :disabled="guestBusy" @click="playGuest">
          {{ guestBusy ? t('common.working') : t('auth.play_guest') }}
        </button>
        <p v-else class="text-xs text-white/60">{{ t('auth.guest_upgrade_note') }}</p>
      </div>
    </form>

    <div v-else-if="step === 2" class="space-y-5">
      <h1 class="font-display text-2xl font-bold neon-text">{{ t('auth.pick_look') }}</h1>
      <CharacterPicker v-model="character" />
      <FlagPicker v-model="country" />
      <button class="btn btn-primary w-full py-3" :disabled="pending" @click="saveLook">
        {{ pending ? t('common.saving') : t('common.continue') }}
      </button>
    </div>

    <div v-else class="space-y-5 text-center">
      <h1 class="font-display text-2xl font-bold neon-text">{{ t('auth.crew_pass') }}</h1>
      <CrewIdCard />
      <p class="text-sm text-white/70">{{ t('auth.crew_pass_body') }}</p>
      <button class="btn btn-primary w-full py-3" @click="mascot.succeed('/lobby')">{{ t('auth.enter_control') }}</button>
    </div>
  </div>
</template>
