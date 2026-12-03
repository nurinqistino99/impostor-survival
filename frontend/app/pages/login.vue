<script setup lang="ts">
import type { UserProfile } from '~/types/api'

definePageMeta({ layout: 'auth', access: 'auth-page' })

const { t } = useI18n()
useHead({ title: () => t('auth.login_title') })
const api = useApi()
const { alert, auth, errorText, mascot, guestBusy, nextPath, playGuest } = useAuthForm()
const { resetEnabled } = useSetup()

const identifier = ref('')
const password = ref('')
const remember = ref(false)
const pending = ref(false)
const errors = reactive<{ identifier: string | null; password: string | null }>({ identifier: null, password: null })

async function submit() {
  if (pending.value) return
  errors.identifier = identifier.value.trim() ? null : t('validation.required')
  errors.password = password.value ? null : t('validation.required')
  if (errors.identifier || errors.password) return
  pending.value = true
  alert.value = null
  try {
    const { user } = await api.post<{ user: UserProfile }>('/auth/login', {
      identifier: identifier.value.trim(),
      password: password.value,
      remember: remember.value,
    })
    auth.setUser(user)
    password.value = ''
    await mascot.succeed(nextPath())
  } catch (err) {
    mascot.fail()
    alert.value = errorText(err)
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <form novalidate class="space-y-5" @submit.prevent="submit">
    <h1 class="font-display text-2xl font-bold neon-text">{{ t('auth.login_title') }}</h1>
    <TextField
      v-model="identifier"
      :label="t('auth.email_or_username')"
      autocomplete="username"
      icon="👤"
      :error="errors.identifier"
      required
    />
    <PasswordInput v-model="password" :label="t('auth.access_code')" autocomplete="current-password" :error="errors.password" cover-eyes required />
    <div class="flex items-center justify-between text-sm">
      <label class="flex cursor-pointer items-center gap-2">
        <input v-model="remember" type="checkbox" class="h-4 w-4 accent-fuchsia-500" />
        {{ t('auth.remember') }}
      </label>
      <NuxtLink v-if="resetEnabled" to="/forgot-password" class="text-sky-300 hover:underline">{{ t('auth.lost_code') }}</NuxtLink>
    </div>
    <p v-if="!resetEnabled" class="rounded-lg border border-amber-300/40 bg-amber-300/10 px-3 py-2 text-xs text-amber-100">
      {{ t('setup.reset_off') }}
    </p>
    <button v-ripple type="submit" class="btn btn-primary w-full py-3" :disabled="pending">
      {{ pending ? t('auth.boarding') : t('auth.login_button') }}
    </button>
    <p class="text-center text-sm text-white/70">
      {{ t('auth.no_account') }}
      <NuxtLink :to="{ path: '/register', query: $route.query }" class="text-fuchsia-300 hover:underline">{{ t('auth.join_crew') }}</NuxtLink>
    </p>
    <div class="border-t border-white/10 pt-4 text-center">
      <button v-if="!auth.isGuest" type="button" class="btn btn-ghost btn-sm" :disabled="guestBusy" @click="playGuest">
        {{ guestBusy ? t('common.working') : t('auth.play_guest') }}
      </button>
      <NuxtLink v-else to="/lobby" class="btn btn-ghost btn-sm">{{ t('auth.continue_guest') }}</NuxtLink>
    </div>
  </form>
</template>
