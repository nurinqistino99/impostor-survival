export function useCountUp(target: Ref<number | null | undefined> | (() => number | null | undefined), duration = 1200) {
  const value = ref(0)
  const source = typeof target === 'function' ? computed(target) : target
  let frame = 0

  function run(to: number) {
    cancelAnimationFrame(frame)
    const from = value.value
    if (document.documentElement.classList.contains('reduce-motion') || duration <= 0) {
      value.value = to
      return
    }
    const start = performance.now()
    const step = (now: number) => {
      const p = Math.min(1, (now - start) / duration)
      const eased = 1 - Math.pow(1 - p, 3)
      value.value = Math.round(from + (to - from) * eased)
      if (p < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
  }

  watch(source, (v) => run(Number(v ?? 0)), { immediate: true })
  onBeforeUnmount(() => cancelAnimationFrame(frame))
  return value
}
