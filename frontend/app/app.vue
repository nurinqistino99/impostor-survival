<script setup lang="ts">
import { useAuthStore } from '~/stores/auth'
import { taglineFor } from '~/utils/constants'

const auth = useAuthStore()
const { locale, setLocale } = useI18n()
const setup = useSetup()
useMotionClasses()
onMounted(() => void setup.ensure())

useHead(() => ({
  htmlAttrs: { lang: locale.value },
  titleTemplate: (title?: string) => (title ? `${title} · Impostor Survival` : `Impostor Survival - ${taglineFor(locale.value)}`),
}))

watch(
  () => auth.language,
  (lang) => {
    if (lang && lang !== locale.value) void setLocale(lang)
  },
)
</script>

<template>
  <div>
    <StarField />
    <OfflineBanner />
    <LoadingScreen v-if="auth.status === 'unknown'" />
    <NuxtLayout>
      <NuxtPage />
    </NuxtLayout>
    <ToastHost />
    <SetupModal />
  </div>
</template>
