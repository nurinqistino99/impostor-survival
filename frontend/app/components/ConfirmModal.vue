<script setup lang="ts">
const open = defineModel<boolean>({ default: false })
const props = withDefaults(
  defineProps<{ title: string; body: string; confirmText: string; danger?: boolean; busy?: boolean }>(),
  { danger: false, busy: false },
)
const emit = defineEmits<{ confirm: [] }>()
const { t } = useI18n()
const dialog = ref<HTMLElement | null>(null)
const titleId = useId()

watch(open, async (v) => {
  if (v) {
    await nextTick()
    dialog.value?.querySelector<HTMLElement>('button')?.focus()
  }
})

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape' && !props.busy) open.value = false
}
</script>

<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="open" class="fixed inset-0 z-[80] flex items-center justify-center bg-black/70 p-4" @keydown="onKey" @click.self="!busy && (open = false)">
        <div ref="dialog" class="glass w-full max-w-md p-6" role="dialog" aria-modal="true" :aria-labelledby="titleId">
          <h2 :id="titleId" class="font-display text-xl font-bold" :class="danger ? 'text-rose-300' : 'neon-text'">{{ title }}</h2>
          <p class="mt-3 text-white/80">{{ body }}</p>
          <slot />
          <div class="mt-6 flex justify-end gap-3">
            <button class="btn btn-ghost" :disabled="busy" @click="open = false">{{ t('common.cancel') }}</button>
            <button class="btn" :class="danger ? 'btn-danger' : 'btn-primary'" :disabled="busy" @click="emit('confirm')">
              {{ busy ? t('common.working') : confirmText }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}
.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}
</style>
