<script setup lang="ts">
import { ApiError } from '~/utils/apiError'
import { validateConfirm, validatePassword } from '~/utils/validation'

definePageMeta({ layout: 'auth', access: 'public' })

const { t } = useI18n()
useHead({ title: () => t('auth.reset_title') })
const route = useRoute()
const api = useApi()
const { alert, errorText, mascot, toast, auth } = useAuthForm()
const token = computed(() => (typeof route.query.token === 'string' ? route.query.token : ''))
const password = ref('')
const confirm = ref('')
const errors = reactive<{ password: string | null; confirm: string | null }>({ password: null, confirm: null })
const pending = ref(false)
const linkProblem = ref<string | null>(null)

async function submit() {
  if (pending.value) return
  const p = validatePassword(password.value)
  const c = validateConfirm(password.value, confirm.value)
  errors.password = p ? t(p) : null
  errors.confirm = c ? t(c) : null
  if (p || c) return
  pending.value = true
  alert.value = null
  try {
    await api.post('/auth/reset-password', { token: token.value, password: password.value, confirm_password: confirm.value })
    password.value = ''
    confirm.value = ''
    auth.clear()
    toast.success(t('auth.reset_done'))
    await mascot.succeed('/login')
  } catch (err) {
    mascot.fail()
    if (err instanceof ApiError && err.code.startsWith('reset_token_')) linkProblem.value = errorText(err)
    else alert.value = errorText(err)
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <div class="space-y-5">
    <h1 class="font-display text-2xl font-bold neon-text">{{ t('auth.reset_title') }}</h1>
    <div v-if="!token || linkProblem" class="space-y-4" role="alert">
      <p class="rounded-lg border border-amber-400/50 bg-amber-500/15 p-3 text-sm">{{ linkProblem ?? t('errors.reset_token_invalid') }}</p>
      <NuxtLink to="/forgot-password" class="btn btn-primary w-full">{{ t('auth.request_new_link') }}</NuxtLink>
    </div>
    <form v-else novalidate class="space-y-5" @submit.prevent="submit">
      <div>
        <PasswordInput v-model="password" :label="t('auth.new_code')" autocomplete="new-password" :error="errors.password" cover-eyes required />
        <StrengthMeter :password="password" />
      </div>
      <PasswordInput v-model="confirm" :label="t('auth.confirm_code')" autocomplete="new-password" :error="errors.confirm" cover-eyes required />
      <button type="submit" class="btn btn-primary w-full py-3" :disabled="pending">
        {{ pending ? t('common.saving') : t('auth.reset_button') }}
      </button>
    </form>
  </div>
</template>
