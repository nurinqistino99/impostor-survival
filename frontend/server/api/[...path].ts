import { joinURL } from 'ufo'

export default defineEventHandler((event) => {
  const config = useRuntimeConfig(event)
  const path = event.path.replace(/^\/api/, '') || '/'
  const ip = config.trustForwardedFor
    ? getRequestIP(event, { xForwardedFor: true })
    : getRequestIP(event)
  return proxyRequest(event, joinURL(config.apiTarget as string, path), {
    headers: ip ? { 'x-forwarded-for': ip } : {},
  })
})
