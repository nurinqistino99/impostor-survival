export default defineNuxtPlugin((nuxtApp) => {
  nuxtApp.vueApp.directive('reveal', {
    mounted(el: HTMLElement) {
      el.classList.add('reveal')
      if (!('IntersectionObserver' in window)) {
        el.classList.add('is-visible')
        return
      }
      const io = new IntersectionObserver(
        (entries) => {
          for (const entry of entries) {
            if (entry.isIntersecting) {
              entry.target.classList.add('is-visible')
              io.unobserve(entry.target)
            }
          }
        },
        { threshold: 0.15 },
      )
      io.observe(el)
    },
  })

  nuxtApp.vueApp.directive('ripple', {
    mounted(el: HTMLElement) {
      el.addEventListener('pointerdown', (e: PointerEvent) => {
        if (document.documentElement.classList.contains('reduce-motion')) return
        const rect = el.getBoundingClientRect()
        const size = Math.max(rect.width, rect.height)
        const dot = document.createElement('span')
        dot.className = 'ripple'
        dot.style.width = dot.style.height = `${size}px`
        dot.style.left = `${e.clientX - rect.left - size / 2}px`
        dot.style.top = `${e.clientY - rect.top - size / 2}px`
        el.appendChild(dot)
        setTimeout(() => dot.remove(), 650)
      })
    },
  })
})
