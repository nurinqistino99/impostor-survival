import tailwindcss from '@tailwindcss/vite'
import { APP_NAME, TAGLINES } from './app/utils/constants'

const title = `${APP_NAME} - ${TAGLINES.primary}`

export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  ssr: false,
  devtools: { enabled: false },
  modules: ['@pinia/nuxt', '@nuxtjs/i18n'],
  pinia: { storesDirs: ['./app/stores/**'] },
  css: ['flag-icons/css/flag-icons.min.css', '~/assets/css/main.css'],
  vite: { plugins: [tailwindcss()] },
  runtimeConfig: {
    apiTarget: 'http://127.0.0.1:8000',
    trustForwardedFor: false,
    public: { apiBase: '/api' },
  },
  app: {
    pageTransition: { name: 'page', mode: 'out-in' },
    head: {
      title,
      htmlAttrs: { lang: 'en' },
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'description', content: `${TAGLINES.primary} ${TAGLINES.secondary}` },
        { name: 'theme-color', content: '#070512' },
        { property: 'og:title', content: title },
        { property: 'og:description', content: `${TAGLINES.primary} ${TAGLINES.secondary}` },
        { property: 'og:type', content: 'website' },
        { name: 'twitter:card', content: 'summary' },
      ],
      link: [{ rel: 'icon', type: 'image/svg+xml', href: '/favicon.svg' }],
    },
  },
  i18n: {
    strategy: 'no_prefix',
    defaultLocale: 'en',
    locales: [
      { code: 'en', language: 'en-US', name: 'English', file: 'en.json' },
      { code: 'ms', language: 'ms-MY', name: 'Bahasa Melayu', file: 'ms.json' },
    ],
    detectBrowserLanguage: {
      useCookie: true,
      cookieKey: 'imp_lang',
      redirectOn: 'root',
      fallbackLocale: 'en',
    },
  },
})
