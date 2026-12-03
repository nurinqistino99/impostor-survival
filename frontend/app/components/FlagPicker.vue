<script setup lang="ts">
import { searchCountries } from '~/utils/countries'

const model = defineModel<string | null>({ default: null })
const { t, locale } = useI18n()
const query = ref('')
const results = computed(() => searchCountries(query.value, locale.value))
const listId = useId()
</script>

<template>
  <div class="space-y-2">
    <label :for="`${listId}-search`" class="field-label">{{ t('flags.search_label') }}</label>
    <input
      :id="`${listId}-search`"
      v-model="query"
      type="search"
      class="neon-input"
      :placeholder="t('flags.search_placeholder')"
      autocomplete="off"
    />
    <ul
      class="max-h-56 overflow-y-auto rounded-xl border border-white/10 bg-black/30 p-1"
      role="listbox"
      :aria-label="t('flags.list_label')"
    >
      <li v-if="!results.length" class="px-3 py-2 text-sm text-white/60">{{ t('flags.no_results') }}</li>
      <li v-for="c in results" :key="c.code">
        <button
          type="button"
          role="option"
          :aria-selected="model === c.code"
          class="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-left text-sm transition hover:bg-white/10"
          :class="model === c.code ? 'bg-fuchsia-500/20 ring-1 ring-fuchsia-400' : ''"
          @click="model = c.code"
        >
          <FlagIcon :code="c.code" />
          <span class="flex-1">{{ c.name }}</span>
          <span class="text-xs text-white/40">{{ c.code }}</span>
        </button>
      </li>
    </ul>
  </div>
</template>
