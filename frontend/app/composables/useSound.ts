import { useAuthStore } from '~/stores/auth'

let ctx: AudioContext | null = null

function audio(): AudioContext | null {
  if (typeof window === 'undefined') return null
  const Ctor = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
  if (!Ctor) return null
  ctx ??= new Ctor()
  if (ctx.state === 'suspended') void ctx.resume()
  return ctx
}

interface Tone {
  freq: number
  to?: number
  dur: number
  type?: OscillatorType
  delay?: number
  gain?: number
}

/** All sounds are generated with the Web Audio API. Off until the player turns sound on. */
export function useSound() {
  const auth = useAuthStore()

  function play(tones: Tone[], override?: { sound: boolean; volume: number }) {
    const prefs = override ?? auth.preferences
    if (!prefs.sound) return
    const ac = audio()
    if (!ac) return
    const master = Math.max(0, Math.min(1, prefs.volume / 100)) * 0.35
    for (const tone of tones) {
      const t0 = ac.currentTime + (tone.delay ?? 0)
      const osc = ac.createOscillator()
      const g = ac.createGain()
      osc.type = tone.type ?? 'sine'
      osc.frequency.setValueAtTime(tone.freq, t0)
      if (tone.to) osc.frequency.exponentialRampToValueAtTime(tone.to, t0 + tone.dur)
      g.gain.setValueAtTime(0.0001, t0)
      g.gain.exponentialRampToValueAtTime(master * (tone.gain ?? 1), t0 + 0.01)
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + tone.dur)
      osc.connect(g).connect(ac.destination)
      osc.start(t0)
      osc.stop(t0 + tone.dur + 0.02)
    }
  }

  return {
    click: () => play([{ freq: 900, dur: 0.04, type: 'square', gain: 0.3 }]),
    blip: () => play([{ freq: 660, to: 990, dur: 0.08, type: 'triangle', gain: 0.5 }]),
    ping: () => play([{ freq: 1320, dur: 0.12, gain: 0.5 }, { freq: 1760, dur: 0.18, delay: 0.06, gain: 0.35 }]),
    chime: () => play([{ freq: 784, dur: 0.15 }, { freq: 1047, dur: 0.25, delay: 0.08 }]),
    laser: (override?: { sound: boolean; volume: number }) =>
      play([{ freq: 1800, to: 120, dur: 0.35, type: 'sawtooth', gain: 0.6 }], override),
    thud: () => play([{ freq: 140, to: 50, dur: 0.3, type: 'sine', gain: 1 }]),
    fanfare: () =>
      play([
        { freq: 523, dur: 0.18 },
        { freq: 659, dur: 0.18, delay: 0.15 },
        { freq: 784, dur: 0.18, delay: 0.3 },
        { freq: 1047, dur: 0.5, delay: 0.45, type: 'triangle' },
      ]),
    whoosh: () => play([{ freq: 600, to: 60, dur: 0.9, type: 'sawtooth', gain: 0.4 }]),
  }
}
