<script setup lang="ts">
const props = defineProps<{ label: string; value: number | null; suffix?: string; icon?: string }>()
const shown = useCountUp(() => props.value ?? 0)
</script>

<template>
  <div class="glass flex flex-col gap-1 p-4">
    <span class="text-xs uppercase tracking-widest text-white/60"><span aria-hidden="true">{{ icon }}</span> {{ label }}</span>
    <span class="font-display text-2xl font-bold neon-text">
      <template v-if="value === null">—</template>
      <template v-else>{{ shown.toLocaleString() }}{{ suffix }}</template>
    </span>
  </div>
</template>
