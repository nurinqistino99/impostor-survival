<script setup lang="ts">
const model = defineModel<boolean>({ default: false })
defineProps<{ label: string; description?: string }>()
const id = useId()
</script>

<template>
  <div class="flex items-center justify-between gap-4 py-2">
    <div>
      <p :id="`${id}-l`" class="font-medium">{{ label }}</p>
      <p v-if="description" class="text-xs text-white/60">{{ description }}</p>
    </div>
    <button
      type="button"
      role="switch"
      :aria-checked="model"
      :aria-labelledby="`${id}-l`"
      class="relative h-7 w-12 shrink-0 rounded-full border transition-colors"
      :class="model ? 'border-emerald-300 bg-emerald-400/40' : 'border-white/20 bg-white/10'"
      @click="model = !model"
    >
      <span class="knob absolute top-0.5 h-5.5 w-5.5 rounded-full bg-white shadow" :class="model ? 'on' : ''" />
    </button>
  </div>
</template>

<style scoped>
.knob {
  width: 1.375rem;
  height: 1.375rem;
  left: 0.125rem;
  transition: transform 0.35s cubic-bezier(0.34, 1.56, 0.64, 1);
}
.knob.on {
  transform: translateX(1.25rem);
}
</style>
