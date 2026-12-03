import { useAuthStore } from '~/stores/auth'
import { useToastStore } from '~/stores/toast'

/** Shared bits for the four Crew Access Terminal pages. */
export function useAuthForm() {
  const alert = useState<string | null>('auth-alert', () => null)
  const route = useRoute()
  const auth = useAuthStore()
  const toast = useToastStore()
  const errorText = useErrorText()
  const mascot = useMascot()
  const guestBusy = ref(false)

  onMounted(() => (alert.value = null))
  onBeforeUnmount(() => (alert.value = null))

  function nextPath(fallback = '/lobby'): string {
    const n = route.query.next
    return typeof n === 'string' && n.startsWith('/') && !n.startsWith('//') ? n : fallback
  }

  async function playGuest() {
    guestBusy.value = true
    try {
      await auth.startGuest()
      await mascot.succeed('/lobby')
    } catch (err) {
      toast.error(errorText(err))
    } finally {
      guestBusy.value = false
    }
  }

  return { alert, auth, toast, errorText, mascot, guestBusy, nextPath, playGuest }
}
