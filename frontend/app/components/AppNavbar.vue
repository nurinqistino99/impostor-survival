<script setup lang="ts">
import { useAuthStore } from '~/stores/auth'

const auth = useAuthStore()
const { t } = useI18n()
const open = ref(false)
const loggingOut = ref(false)

async function logout() {
  loggingOut.value = true
  try {
    await auth.logout()
    await navigateTo('/')
  } finally {
    loggingOut.value = false
  }
}
</script>

<template>
  <header class="sticky top-0 z-40 border-b border-white/5 bg-[#070512]/70 backdrop-blur-md">
    <nav class="mx-auto flex max-w-6xl items-center gap-4 px-4 py-3" :aria-label="t('nav.main')">
      <NuxtLink to="/" class="flex items-center gap-2">
        <CharacterSvg :character="auth.character" :size="28" :blink="false" />
        <span class="font-display text-sm font-bold tracking-widest neon-text sm:text-base">IMPOSTOR SURVIVAL</span>
      </NuxtLink>
      <button class="ml-auto rounded-lg p-2 md:hidden" :aria-expanded="open" :aria-label="t('nav.menu')" @click="open = !open">
        <span class="block h-0.5 w-5 bg-white" /><span class="mt-1 block h-0.5 w-5 bg-white" /><span class="mt-1 block h-0.5 w-5 bg-white" />
      </button>
      <div
        class="absolute left-0 right-0 top-full flex-col gap-3 border-b border-white/10 bg-[#070512]/95 p-4 md:static md:ml-auto md:flex md:flex-row md:items-center md:border-0 md:bg-transparent md:p-0"
        :class="open ? 'flex' : 'hidden'"
        @click="open = false"
      >
        <template v-if="auth.isPlayer">
          <NuxtLink to="/lobby" class="nav-link">{{ t('nav.lobby') }}</NuxtLink>
          <NuxtLink to="/history" class="nav-link">{{ t('nav.history') }}</NuxtLink>
        </template>
        <NuxtLink to="/leaderboard" class="nav-link">{{ t('nav.leaderboard') }}</NuxtLink>
        <NuxtLink v-if="auth.isUser" to="/profile" class="nav-link">{{ t('nav.profile') }}</NuxtLink>
        <NuxtLink v-if="auth.isPlayer" to="/settings" class="nav-link">{{ t('nav.settings') }}</NuxtLink>
        <LanguageSwitcher />
        <template v-if="auth.isPlayer">
          <span class="flex items-center gap-2 rounded-full bg-white/5 px-3 py-1 text-sm">
            <FlagIcon :code="auth.country" size="0.95rem" />
            {{ auth.displayName }}
          </span>
          <button v-if="auth.isUser" class="btn btn-ghost btn-sm" :disabled="loggingOut" @click="logout">{{ t('nav.logout') }}</button>
          <NuxtLink v-else to="/register" class="btn btn-primary btn-sm">{{ t('nav.create_account') }}</NuxtLink>
        </template>
        <template v-else>
          <NuxtLink to="/login" class="btn btn-ghost btn-sm">{{ t('nav.login') }}</NuxtLink>
          <NuxtLink to="/register" class="btn btn-primary btn-sm">{{ t('nav.register') }}</NuxtLink>
        </template>
      </div>
    </nav>
  </header>
</template>

<style scoped>
.nav-link {
  font-size: 0.9rem;
  color: #cfc4ff;
  transition: color 0.2s, text-shadow 0.2s;
}
.nav-link:hover,
.nav-link.router-link-active {
  color: #fff;
  text-shadow: 0 0 10px rgba(177, 92, 255, 0.9);
}
</style>
