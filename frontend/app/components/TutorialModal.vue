<script setup lang="ts">
import { useAuthStore } from '~/stores/auth'

const open = defineModel<boolean>({ default: false })
const emit = defineEmits<{ start: [] }>()
const { t } = useI18n()
const auth = useAuthStore()
const step = ref(0)
const dialog = ref<HTMLElement | null>(null)
const titleId = useId()

watch(open, async (v) => {
  if (v) {
    step.value = 0
    await nextTick()
    dialog.value?.focus()
  }
})

async function close(start = false) {
  open.value = false
  if (auth.isPlayer && !auth.preferences.tutorial_completed) {
    try {
      await auth.savePreferences({ tutorial_completed: true })
    } catch {
      /* not critical */
    }
  }
  if (start) emit('start')
}

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') void close()
  if (e.key === 'ArrowRight' && step.value < 2) step.value++
  if (e.key === 'ArrowLeft' && step.value > 0) step.value--
}
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="fixed inset-0 z-[85] flex items-center justify-center bg-black/75 p-4" @keydown="onKey">
      <div
        ref="dialog"
        tabindex="-1"
        class="glass w-full max-w-lg p-6 outline-none"
        role="dialog"
        aria-modal="true"
        :aria-labelledby="titleId"
      >
        <p class="text-xs uppercase tracking-[0.3em] text-sky-300">{{ t('tutorial.step', { n: step + 1 }) }}</p>
        <h2 :id="titleId" class="mt-1 font-display text-2xl font-bold neon-text">{{ t(`tutorial.s${step + 1}_title`) }}</h2>

        <div class="my-5 flex h-36 items-center justify-center rounded-2xl bg-black/30" aria-hidden="true">
          <div v-if="step === 0" class="flex items-center gap-6">
            <CharacterSvg character="blue_guardian" pose="hit" :size="70" />
            <div class="space-y-2">
              <div class="flex gap-1"><span v-for="(c, i) in 'R_C_ET'" :key="i" class="demo-slot">{{ c === '_' ? '' : c }}</span></div>
              <div class="flex gap-1"><span v-for="n in 6" :key="n" class="demo-life" :class="{ off: n > 5 }" /></div>
            </div>
          </div>
          <div v-else-if="step === 1" class="relative h-20 w-72">
            <div class="absolute left-0 right-0 top-1/2 h-1 rounded bg-gradient-to-r from-sky-400 via-fuchsia-400 to-emerald-400" />
            <div class="demo-walk absolute top-0"><CharacterSvg character="yellow_explorer" pose="walk" :size="36" /></div>
            <span class="absolute right-0 top-1/2 -translate-y-1/2 text-2xl">🚀</span>
          </div>
          <div v-else class="flex gap-6 text-4xl">
            <span title="Scan">📡</span><span title="Hint">💡</span><span class="demo-lock" title="Sabotage">🔒</span>
          </div>
        </div>

        <p class="text-white/85">{{ t(`tutorial.s${step + 1}_body`) }}</p>

        <div class="mt-6 flex items-center justify-between gap-2">
          <button class="btn btn-ghost btn-sm" @click="close()">{{ t('tutorial.skip') }}</button>
          <div class="flex gap-2">
            <button class="btn btn-ghost btn-sm" :disabled="step === 0" @click="step--">{{ t('common.back') }}</button>
            <button v-if="step < 2" class="btn btn-primary btn-sm" @click="step++">{{ t('tutorial.next') }}</button>
            <button v-else class="btn btn-primary btn-sm" @click="close(true)">{{ t('tutorial.start') }}</button>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.demo-slot {
  display: inline-flex;
  width: 1.6rem;
  height: 2rem;
  align-items: center;
  justify-content: center;
  border-bottom: 2px solid #b15cff;
  font-weight: 800;
  color: #39ff9f;
}
.demo-life {
  width: 10px;
  height: 16px;
  border-radius: 3px;
  background: #39ff9f;
  box-shadow: 0 0 8px #39ff9f;
}
.demo-life.off {
  background: #ff3d6e;
  box-shadow: none;
  animation: fade-life 1.6s ease-in-out infinite;
}
@keyframes fade-life {
  50% { opacity: 0.2; }
}
.demo-walk {
  animation: demo-walk 4s ease-in-out infinite;
}
@keyframes demo-walk {
  from { left: 0; }
  to { left: 85%; }
}
.demo-lock {
  animation: locked-demo 0.7s steps(2) infinite;
}
@keyframes locked-demo {
  50% { opacity: 0.3; }
}
</style>
