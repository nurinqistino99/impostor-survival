export type MascotMood = 'idle' | 'cover' | 'hit' | 'happy'

/** Shared mood of the impostor that peeks from the auth panel. */
export function useMascot() {
  const mood = useState<MascotMood>('mascot-mood', () => 'idle')
  const airlock = useState<boolean>('airlock-open', () => false)
  const shake = useState<number>('panel-shake', () => 0)

  function fail() {
    mood.value = 'hit'
    shake.value++
    setTimeout(() => {
      if (mood.value === 'hit') mood.value = 'idle'
    }, 900)
  }

  async function succeed(to: string) {
    mood.value = 'happy'
    airlock.value = true
    const reduce = document.documentElement.classList.contains('reduce-motion')
    await new Promise((r) => setTimeout(r, reduce ? 50 : 900))
    await navigateTo(to)
    airlock.value = false
    mood.value = 'idle'
  }

  return { mood, airlock, shake, fail, succeed }
}
