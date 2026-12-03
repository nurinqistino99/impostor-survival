<script setup lang="ts">
import type { SetupStatus } from '~/composables/useSetup'
import { useToastStore } from '~/stores/toast'

const { t } = useI18n()
const api = useApi()
const toast = useToastStore()
const errorText = useErrorText()
const { status, open } = useSetup()

const form = reactive({
  apiKey: '',
  model: 'gpt-4o-mini',
  email: '',
  appPassword: '',
  host: '',
  port: '' as string | number,
})
const showKey = ref(false)
const advanced = ref(false)
const otherProvider = ref(false)
const keyState = ref<'idle' | 'testing' | 'ok' | 'bad'>('idle')
const keyMessage = ref<string | null>(null)
const emailState = ref<'idle' | 'testing' | 'ok' | 'bad'>('idle')
const emailMessage = ref<string | null>(null)
const saving = ref(false)
const titleId = useId()

const required = computed(() => !!status.value?.setup_required)
const keyRejected = computed(() => status.value?.key_status === 'key_rejected' || status.value?.key_status === 'key_no_credit')
const usingSavedKey = computed(() => !form.apiKey.trim() && !!status.value?.has_key && !keyRejected.value)
const canSave = computed(() => !saving.value && (keyState.value === 'ok' || usingSavedKey.value))
const emailFilled = computed(() => !!form.email.trim())

watch(
  open,
  (v) => {
    if (!v) return
    const st = status.value as SetupStatus | null
    form.apiKey = ''
    form.appPassword = ''
    form.model = st?.model || 'gpt-4o-mini'
    form.email = st?.email || ''
    form.host = ''
    form.port = ''
    otherProvider.value = false
    keyState.value = 'idle'
    keyMessage.value = keyRejected.value ? t('setup.key_rejected_later') : null
    emailState.value = 'idle'
    emailMessage.value = null
  },
  { immediate: true },
)
watch(() => form.apiKey, () => {
  keyState.value = 'idle'
  keyMessage.value = null
})

async function testKey() {
  if (!form.apiKey.trim() && !status.value?.has_key) {
    keyState.value = 'bad'
    keyMessage.value = t('setup.key_required')
    return
  }
  keyState.value = 'testing'
  try {
    const res = await api.post<{ ok: boolean; code: string | null }>('/setup/test-key', { api_key: form.apiKey.trim() || null })
    keyState.value = res.ok ? 'ok' : 'bad'
    keyMessage.value = res.ok ? t('setup.key_ok') : t(`setup.codes.${res.code ?? 'key_rejected'}`)
  } catch (err) {
    keyState.value = 'bad'
    keyMessage.value = errorText(err)
  }
}

async function testEmail() {
  emailState.value = 'testing'
  emailMessage.value = null
  try {
    const res = await api.post<{ ok: boolean; code: string | null; smtp_host: string; smtp_port: number }>('/setup/test-email', {
      email: form.email.trim(),
      app_password: form.appPassword,
      smtp_host: otherProvider.value && form.host ? form.host : null,
      smtp_port: otherProvider.value && form.port ? Number(form.port) : null,
    })
    emailState.value = res.ok ? 'ok' : 'bad'
    emailMessage.value = res.ok ? t('setup.email_ok', { host: res.smtp_host }) : t(`setup.codes.${res.code ?? 'email_failed'}`)
  } catch (err) {
    emailState.value = 'bad'
    if ((err as { code?: string }).code === 'smtp_unknown') {
      otherProvider.value = true
      emailMessage.value = t('setup.codes.smtp_unknown')
    } else {
      emailMessage.value = errorText(err)
    }
  }
}

async function save(skipEmail: boolean) {
  if (!canSave.value) return
  saving.value = true
  try {
    const body: Record<string, unknown> = {
      api_key: form.apiKey.trim() || null,
      model: form.model.trim() || null,
      skip_email: skipEmail,
    }
    if (!skipEmail && emailFilled.value) {
      body.email = form.email.trim()
      body.app_password = form.appPassword || null
      if (otherProvider.value && form.host) {
        body.smtp_host = form.host
        body.smtp_port = form.port ? Number(form.port) : null
      }
    }
    status.value = await api.post<SetupStatus>('/setup/save', body)
    form.apiKey = ''
    form.appPassword = ''
    open.value = false
    toast.success(t('setup.saved'))
  } catch (err) {
    toast.error(errorText(err))
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="fixed inset-0 z-[96] overflow-y-auto bg-black/80">
      <div class="flex min-h-full items-center justify-center p-4">
      <div class="glass my-6 w-full max-w-lg space-y-5 p-6" role="dialog" aria-modal="true" :aria-labelledby="titleId">
        <div class="flex items-start gap-3">
          <CharacterSvg character="black_agent" pose="wave" :size="56" />
          <div class="flex-1">
            <h2 :id="titleId" class="font-display text-2xl font-bold neon-text">{{ t('setup.title') }}</h2>
            <p class="text-sm text-white/70">{{ t('setup.intro') }}</p>
          </div>
          <button v-if="!required" class="rounded-lg px-2 text-white/60 hover:text-white" :aria-label="t('common.close')" @click="open = false">✕</button>
        </div>

        <!-- OpenAI key -->
        <section class="space-y-2">
          <label for="setup-key" class="field-label">{{ t('setup.key_label') }} *</label>
          <div class="relative">
            <input
              id="setup-key"
              v-model="form.apiKey"
              :type="showKey ? 'text' : 'password'"
              class="neon-input pr-16 font-mono"
              :placeholder="status?.key_hint ? t('setup.key_saved', { hint: status.key_hint }) : 'sk-...'"
              autocomplete="off"
              spellcheck="false"
            />
            <button type="button" class="absolute right-2 top-1/2 -translate-y-1/2 px-2 text-xs text-white/70" @click="showKey = !showKey">
              {{ showKey ? t('auth.hide') : t('auth.show') }}
            </button>
          </div>
          <div class="flex flex-wrap items-center justify-between gap-2 text-xs">
            <a href="https://platform.openai.com/api-keys" target="_blank" rel="noopener noreferrer" class="text-sky-300 underline">{{ t('setup.where_key') }}</a>
            <button type="button" class="btn btn-ghost btn-sm" :disabled="keyState === 'testing'" @click="testKey">
              {{ keyState === 'testing' ? t('common.working') : t('setup.test_key') }}
            </button>
          </div>
          <p v-if="keyMessage" class="text-sm" :class="keyState === 'ok' ? 'text-emerald-300' : 'text-rose-300'" role="status">{{ keyMessage }}</p>
          <p class="text-xs text-white/50">{{ t('setup.key_privacy') }}</p>
          <button type="button" class="text-xs text-white/60 underline" :aria-expanded="advanced" @click="advanced = !advanced">{{ t('setup.advanced') }}</button>
          <div v-if="advanced">
            <label for="setup-model" class="field-label">{{ t('setup.model') }}</label>
            <input id="setup-model" v-model="form.model" class="neon-input" autocomplete="off" />
          </div>
        </section>

        <!-- optional email -->
        <section class="space-y-2 border-t border-white/10 pt-4">
          <p class="font-semibold">{{ t('setup.email_title') }} <span class="text-xs font-normal text-white/50">({{ t('setup.optional') }})</span></p>
          <p class="text-xs text-white/60">{{ t('setup.email_why') }}</p>
          <label for="setup-email" class="field-label">{{ t('auth.email') }}</label>
          <input id="setup-email" v-model="form.email" type="email" class="neon-input" autocomplete="email" />
          <label for="setup-app-pw" class="field-label">{{ t('setup.app_password') }}</label>
          <input id="setup-app-pw" v-model="form.appPassword" type="password" class="neon-input" autocomplete="off" />
          <p class="text-xs text-white/60">{{ t('setup.app_password_help') }}</p>
          <button type="button" class="text-xs text-sky-300 underline" @click="otherProvider = !otherProvider">{{ t('setup.other_provider') }}</button>
          <div v-if="otherProvider" class="grid grid-cols-[1fr_6rem] gap-2">
            <input v-model="form.host" class="neon-input" :placeholder="t('setup.smtp_host')" :aria-label="t('setup.smtp_host')" />
            <input v-model="form.port" class="neon-input" placeholder="587" inputmode="numeric" :aria-label="t('setup.smtp_port')" />
          </div>
          <div class="flex items-center gap-2">
            <button type="button" class="btn btn-ghost btn-sm" :disabled="!emailFilled || !form.appPassword || emailState === 'testing'" @click="testEmail">
              {{ emailState === 'testing' ? t('common.working') : t('setup.test_email') }}
            </button>
            <p v-if="emailMessage" class="text-xs" :class="emailState === 'ok' ? 'text-emerald-300' : 'text-rose-300'" role="status">{{ emailMessage }}</p>
          </div>
          <p class="text-xs text-amber-200">{{ t('setup.no_email_warning') }}</p>
        </section>

        <div class="flex flex-wrap justify-end gap-2 border-t border-white/10 pt-4">
          <button type="button" class="btn btn-ghost" :disabled="!canSave" @click="save(true)">{{ t('setup.skip_email') }}</button>
          <button type="button" class="btn btn-primary" :disabled="!canSave || (emailFilled && !form.appPassword && form.email.trim() !== status?.email)" @click="save(false)">
            {{ saving ? t('common.saving') : t('setup.save_play') }}
          </button>
        </div>
        <p v-if="!canSave" class="text-right text-xs text-white/50">{{ t('setup.test_first') }}</p>
      </div>
      </div>
    </div>
  </Teleport>
</template>