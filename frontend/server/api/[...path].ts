import { joinURL } from 'ufo'

/**
 * Development layout only: the browser calls /api/... on the Nuxt server, which checks the
 * path against this allow-list and forwards it to FastAPI. Anything else gets 404.
 * (In the installed game FastAPI serves the page and /api itself; its own route table is the allow-list.)
 */
const ID = '[A-Za-z0-9-]{1,64}'
const ALLOW: [string, RegExp][] = [
  ['POST', /^\/auth\/(register|login|logout|logout-all|forgot-password|reset-password)$/],
  ['GET', /^\/auth\/me$/],
  ['POST', /^\/guest\/session$/],
  ['GET', /^\/guest\/me$/],
  ['GET', /^\/users\/(me|me\/summary|username-available)$/],
  ['PATCH', /^\/users\/me\/(username|password|character|country|preferences)$/],
  ['DELETE', /^\/users\/me$/],
  ['POST', /^\/games$/],
  ['GET', /^\/games(\/latest)?$/],
  ['GET', new RegExp(`^/games/${ID}$`)],
  ['POST', new RegExp(`^/games/${ID}/(guess-letter|guess-word|scan|hint|abandon)$`)],
  ['GET', /^\/(leaderboard|health|meta)$/],
  ['GET', /^\/setup\/status$/],
  ['POST', /^\/setup\/(test-key|test-email|save)$/],
]

function isAllowed(method: string, path: string): boolean {
  const clean = path.split('?')[0] ?? ''
  return ALLOW.some(([m, re]) => m === method.toUpperCase() && re.test(clean))
}

export default defineEventHandler((event) => {
  const config = useRuntimeConfig(event)
  const path = event.path.replace(/^\/api/, '') || '/'
  if (!isAllowed(event.method, path)) {
    setResponseStatus(event, 404)
    return { code: 'not_found', message: 'Not found.' }
  }
  const ip = config.trustForwardedFor
    ? getRequestIP(event, { xForwardedFor: true })
    : getRequestIP(event)
  return proxyRequest(event, joinURL(config.apiTarget as string, path), {
    headers: ip ? { 'x-forwarded-for': ip } : {},
  })
})
