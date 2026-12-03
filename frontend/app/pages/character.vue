<script setup lang="ts">
import { useAuthStore } from '~/stores/auth'
import { useToastStore } from '~/stores/toast'

definePageMeta({ access: 'player' })

const { t } = useI18n()
useHead({ title: () => t('characters.page_title') })
const auth = useAuthStore()
const toast = useToastStore()
const errorText = useErrorText()
const sound = useSound()
const character = ref(auth.character)
const country = ref<string | null>(auth.country)
const pending = ref(false)
const dirty = computed(() => character.value !== auth.character || country.value !== auth.country)

async function save() {
  if (pending.value || !dirty.value) return
  pending.value = true
  try {
    if (character.value !== auth.character) await auth.setCharacter(character.value)
    if (country.value !== auth.country) await auth.setCountry(country.value)
    sound.ping()
    toast.success(t('common.saved'))
    await navigateTo('/lobby')
  } catch (err) {
    toast.error(errorText(err))
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <div class="space-y-8">
    <header class="flex flex-wrap items-center justify-between gap-4">
      <h1 class="font-display text-3xl font-bold neon-text">{{ t('characters.page_title') }}</h1>
      <div class="flex gap-3">
        <NuxtLink to="/lobby" class="btn btn-ghost">{{ t('common.back') }}</NuxtLink>
        <button class="btn btn-primary" :disabled="pending || !dirty" @click="save">
          {{ pending ? t('common.saving') : t('common.save') }}
        </button>
      </div>
    </header>
    <div class="grid gap-8 lg:grid-cols-[1.4fr_1fr]">
      <section class="glass p-5">
        <h2 class="mb-4 font-semibold">{{ t('characters.choose') }}</h2>
        <CharacterPicker v-model="character" />
      </section>
      <section class="glass p-5">
        <h2 class="mb-4 font-semibold">{{ t('flags.title') }}</h2>
        <div class="mb-4 flex items-center gap-3 text-sm">
          <FlagIcon :code="country" size="2rem" />
          <button v-if="country" class="text-white/60 underline" @click="country = null">{{ t('flags.clear') }}</button>
        </div>
        <FlagPicker v-model="country" />
      </section>
    </div>
  </div>
</template>
