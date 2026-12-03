import { useAuthStore } from '~/stores/auth'

export type PageAccess = 'public' | 'player' | 'user' | 'auth-page'

export default defineNuxtRouteMiddleware(async (to) => {
  const auth = useAuthStore()
  if (auth.status === 'unknown') {
    try {
      await auth.refresh()
    } catch {
      auth.clear()
    }
  }
  const access = (to.meta.access as PageAccess | undefined) ?? 'public'
  if (access === 'player' && !auth.isPlayer) {
    return navigateTo({ path: '/login', query: { next: to.fullPath } })
  }
  if (access === 'user' && !auth.isUser) {
    if (auth.isGuest) return navigateTo('/lobby')
    return navigateTo({ path: '/login', query: { next: to.fullPath } })
  }
  if (access === 'auth-page' && auth.isUser) {
    return navigateTo('/lobby')
  }
})
