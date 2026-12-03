<script setup lang="ts">
const model = defineModel<string>({ default: '' })
defineProps<{
  label: string
  type?: string
  autocomplete?: string
  icon?: string
  error?: string | null
  hint?: string | null
  placeholder?: string
  maxlength?: number
  required?: boolean
}>()
const id = useId()
</script>

<template>
  <div>
    <label :for="id" class="field-label">{{ label }}</label>
    <div class="relative">
      <span v-if="icon" class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 opacity-60" aria-hidden="true">{{ icon }}</span>
      <input
        :id="id"
        v-model="model"
        :type="type ?? 'text'"
        class="neon-input"
        :class="{ 'pl-9': icon }"
        :autocomplete="autocomplete"
        :placeholder="placeholder"
        :maxlength="maxlength"
        :required="required"
        :aria-invalid="!!error"
        :aria-describedby="error || hint ? `${id}-msg` : undefined"
      />
    </div>
    <p v-if="error" :id="`${id}-msg`" class="field-error" role="alert">{{ error }}</p>
    <p v-else-if="hint" :id="`${id}-msg`" class="mt-1 text-xs text-white/60">{{ hint }}</p>
  </div>
</template>
