<script setup lang="ts">
const model = defineModel<string>({ default: '' })
const props = defineProps<{
  label: string
  autocomplete: string
  error?: string | null
  coverEyes?: boolean
  required?: boolean
}>()
const { t } = useI18n()
const show = ref(false)
const id = useId()
const { mood } = useMascot()

function focus() {
  if (props.coverEyes) mood.value = 'cover'
}
function blur() {
  if (mood.value === 'cover') mood.value = 'idle'
}
</script>

<template>
  <div>
    <label :for="id" class="field-label">{{ label }}</label>
    <div class="relative">
      <span class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 opacity-60" aria-hidden="true">🔒</span>
      <input
        :id="id"
        v-model="model"
        :type="show ? 'text' : 'password'"
        class="neon-input pl-9 pr-16"
        :autocomplete="autocomplete"
        :aria-invalid="!!error"
        :aria-describedby="error ? `${id}-err` : undefined"
        :required="required"
        @focus="focus"
        @blur="blur"
      />
      <button
        type="button"
        class="absolute right-2 top-1/2 -translate-y-1/2 rounded-md px-2 py-1 text-xs text-white/70 hover:text-white"
        :aria-pressed="show"
        :aria-label="show ? t('auth.hide_password') : t('auth.show_password')"
        @click="show = !show"
      >
        {{ show ? t('auth.hide') : t('auth.show') }}
      </button>
    </div>
    <p v-if="error" :id="`${id}-err`" class="field-error" role="alert">{{ error }}</p>
  </div>
</template>
