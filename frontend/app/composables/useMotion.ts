import { useAuthStore } from '~/stores/auth'

/** Applies reduce-motion, particles and tab-visibility classes to <html>. */
export function useMotionClasses() {
  const auth = useAuthStore()
  const osReduce = ref(false)

  onMounted(() => {
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)')
    osReduce.value = mq.matches
    mq.addEventListener('change', (e) => (osReduce.value = e.matches))
    const onVisibility = () => document.documentElement.classList.toggle('tab-hidden', document.hidden)
    document.addEventListener('visibilitychange', onVisibility)
  })

  watchEffect(() => {
    if (typeof document === 'undefined') return
    const pref = auth.preferences.reduce_motion
    const reduce = pref === null ? osReduce.value : pref
    document.documentElement.classList.toggle('reduce-motion', reduce)
    document.documentElement.classList.toggle('no-particles', !auth.preferences.particles)
  })
}
