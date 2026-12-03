export interface SetupStatus {
  desktop: boolean
  setup_required: boolean
  has_key: boolean
  key_hint: string | null
  key_status: 'ok' | 'missing' | 'key_rejected' | 'key_no_credit'
  model: string
  email: string | null
  smtp_host: string | null
  smtp_port: number | null
  reset_enabled: boolean
}

/** Installed-game setup state (OpenAI key + optional email). */
export function useSetup() {
  const status = useState<SetupStatus | null>('setup-status', () => null)
  const open = useState<boolean>('setup-open', () => false)
  const api = useApi()

  async function refresh(): Promise<SetupStatus | null> {
    try {
      status.value = await api.get<SetupStatus>('/setup/status')
    } catch {
      status.value = null
    }
    return status.value
  }

  async function ensure() {
    const st = status.value ?? (await refresh())
    if (st?.setup_required || st?.key_status === 'key_rejected') open.value = true
  }

  const resetEnabled = computed(() => status.value?.reset_enabled ?? true)

  return { status, open, refresh, ensure, resetEnabled }
}
