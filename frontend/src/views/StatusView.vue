<script setup>
import { api } from '../api/client.js'
import { Button, Card, MessagePlugin, Title } from 'tdesign-vue-next'
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n({ useScope: 'global' })

const loading = ref(false)

async function checkStatus() {
  loading.value = true
  const pendingMessage = MessagePlugin.loading(t('status.checking'), 0)
  try {
    const { data: result } = await api.get('/health')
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
      <Title level="h1">{{ t('status.title') }}</Title>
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

.intro {
  margin-block: clamp(2rem, 7vw, 5rem) 2rem;
}
</style>
