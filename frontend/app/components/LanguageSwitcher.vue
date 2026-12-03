<script setup lang="ts">
import { useAuthStore } from '~/stores/auth'
import { useToastStore } from '~/stores/toast'

const { locale, locales, setLocale, t } = useI18n()
const auth = useAuthStore()
const toast = useToastStore()
const errorText = useErrorText()
const busy = ref(false)
const selectId = useId()

async function change(e: Event) {
  const code = (e.target as HTMLSelectElement).value as 'en' | 'ms'
  if (code === locale.value) return
  busy.value = true
  try {
    await setLocale(code)
    if (auth.isPlayer) await auth.savePreferences({ language: code })
  } catch (err) {
    toast.error(errorText(err))
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="flex items-center gap-2">
    <label :for="selectId" class="sr-only">{{ t('nav.language') }}</label>
    <select
      :id="selectId"
      :value="locale"
      :disabled="busy"
      class="rounded-full border border-white/20 bg-black/40 px-3 py-1.5 text-sm"
      @change="change"
    >
      <option v-for="l in locales" :key="l.code" :value="l.code">{{ l.name }}</option>
    </select>
  </div>
</template>
