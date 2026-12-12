<script setup>
import { api } from '../api/client.js'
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
      <t-title level="h1">{{ t('status.title') }}</t-title>
    </section>
    <t-card :title="t('status.api')">
      <t-button variant="outline" :loading="loading" @click="checkStatus">{{
        t('status.retry')
      }}</t-button>
    </t-card>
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
