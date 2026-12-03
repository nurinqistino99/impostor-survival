<script setup lang="ts">
const { t } = useI18n()
</script>

<template>
  <div class="flex min-h-screen flex-col">
    <a href="#main" class="sr-only focus:not-sr-only focus:fixed focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-black focus:p-2">
      {{ t('common.skip_to_content') }}
    </a>
    <AppNavbar />
    <main id="main" class="mx-auto w-full max-w-6xl flex-1 px-4 py-8">
      <slot />
    </main>
    <footer class="border-t border-white/5 py-6 text-center text-xs text-white/50">
      <div class="mx-auto flex max-w-6xl flex-wrap items-center justify-center gap-4 px-4">
        <span>© {{ new Date().getFullYear() }} Impostor Survival</span>
        <NuxtLink to="/terms" class="hover:text-white">{{ t('footer.terms') }}</NuxtLink>
        <NuxtLink to="/privacy" class="hover:text-white">{{ t('footer.privacy') }}</NuxtLink>
        <LanguageSwitcher />
      </div>
    </footer>
  </div>
</template>
