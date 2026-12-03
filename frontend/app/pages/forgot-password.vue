<script setup lang="ts">
import { validateEmail } from '~/utils/validation'

definePageMeta({ layout: 'auth', access: 'auth-page' })

const { t } = useI18n()
useHead({ title: () => t('auth.forgot_title') })
const api = useApi()
const { alert, errorText, mascot } = useAuthForm()
const { resetEnabled } = useSetup()
const email = ref('')
const error = ref<string | null>(null)
const pending = ref(false)
const sent = ref(false)

async function submit() {
  if (pending.value) return
  const v = validateEmail(email.value)
  error.value = v ? t(v) : null
  if (v) return
  pending.value = true
  alert.value = null
  try {
    await api.post('/auth/forgot-password', { email: email.value.trim() })
    sent.value = true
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
    <h1 class="font-display text-2xl font-bold neon-text">{{ t('auth.forgot_title') }}</h1>
    <p class="text-sm text-white/70">{{ t('auth.forgot_body') }}</p>
    <p v-if="!resetEnabled" class="rounded-lg border border-amber-300/40 bg-amber-300/10 p-3 text-sm text-amber-100" role="status">
      {{ t('setup.reset_off') }}
    </p>
    <div v-if="sent" class="rounded-lg border border-emerald-400/50 bg-emerald-500/15 p-3 text-sm" role="status">
      {{ t('auth.forgot_sent') }}
    </div>
    <TextField v-model="email" :label="t('auth.email')" type="email" autocomplete="email" icon="✉" :error="error" required />
    <button type="submit" class="btn btn-primary w-full py-3" :disabled="pending || !resetEnabled">
      {{ pending ? t('common.working') : t('auth.send_link') }}
    </button>
    <p class="text-center text-sm"><NuxtLink to="/login" class="text-sky-300 hover:underline">← {{ t('auth.back_to_login') }}</NuxtLink></p>
  </form>
</template>
