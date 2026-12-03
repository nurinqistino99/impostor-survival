# Impostor Survival – frontend

Nuxt 4 SPA. All game rules live in the Python backend; this app only presents and animates.

```bash
cp .env.example .env      # Windows: copy .env.example .env
npm install
npm test                  # vitest: i18n parity, API error mapping, validation
npm run dev               # http://localhost:3000 (backend must run on :8000)
```

- `/api/*` is forwarded to `NUXT_API_TARGET` by `server/api/[...path].ts`, so the browser only talks to one origin
  and the backend's HttpOnly SameSite=Lax cookies work.
- Taglines live in `app/utils/constants.ts`.
- All UI text is in `i18n/locales/en.json` and `ms.json` (identical keys, checked by `tests/i18n.spec.ts`).
- Passwords and tokens are never written to localStorage. Only non-sensitive UI preferences for visitors are cached there.
