<script setup lang="ts">
const { t } = useI18n()
const offline = ref(false)
function update() {
  offline.value = !navigator.onLine
}
onMounted(() => {
  update()
  window.addEventListener('online', update)
  window.addEventListener('offline', update)
})
onBeforeUnmount(() => {
  window.removeEventListener('online', update)
  window.removeEventListener('offline', update)
})
</script>

<template>
  <div v-if="offline" class="fixed inset-x-0 top-0 z-[95] flex items-center justify-center gap-3 bg-rose-600/90 px-4 py-2 text-sm font-semibold" role="alert">
    📡 {{ t('errorpage.offline') }}
    <button class="rounded bg-white/20 px-2 py-0.5" @click="update">{{ t('common.retry') }}</button>
  </div>
</template>