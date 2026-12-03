<script setup lang="ts">
import { countryName } from '~/utils/countries'

const props = withDefaults(defineProps<{ code?: string | null; size?: string }>(), { code: null, size: '1.25rem' })
const { locale, t } = useI18n()
const label = computed(() => (props.code ? countryName(props.code, locale.value) : t('flags.none')))
</script>

<template>
  <span
    v-if="code"
    class="fi rounded-sm shadow"
    :class="`fi-${code.toLowerCase()}`"
    :style="{ fontSize: size }"
    role="img"
    :aria-label="label"
    :title="label"
  />
  <span v-else class="inline-block rounded-sm border border-dashed border-white/30" :style="{ width: size, height: `calc(${size} * 0.75)` }" role="img" :aria-label="label" />
</template>
