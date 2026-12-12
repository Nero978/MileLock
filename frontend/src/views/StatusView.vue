<script setup>
import { Button, Card, MessagePlugin } from 'tdesign-vue-next'
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n({ useScope: 'global' })

const loading = ref(false)

async function checkStatus() {
  loading.value = true
  const pendingMessage = MessagePlugin.loading(t('status.checking'), 0)
  try {
    const response = await fetch('/api/health', { cache: 'no-store' })
    if (!response.ok) throw new Error('Health request failed')
    const result = await response.json()
    MessagePlugin.close(pendingMessage)
    if (result.status === 'ok') MessagePlugin.success(t('status.online'))
    else MessagePlugin.warning(t('status.unexpected'))
  } catch {
    MessagePlugin.close(pendingMessage)
    MessagePlugin.error(t('status.unavailable'))
  } finally {
    loading.value = false
  }
}

onMounted(checkStatus)
</script>

<template>
  <div class="shell status-page">
    <section class="intro">
      <h1>{{ t('status.title') }}</h1>
    </section>
    <Card :title="t('status.api')">
      <Button variant="outline" :loading="loading" @click="checkStatus">{{
        t('status.retry')
      }}</Button>
    </Card>
  </div>
</template>

<style scoped>
.status-page {
  padding-bottom: 4rem;
}
</style>
