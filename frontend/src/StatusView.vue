<script setup>
import { Button, Card } from 'tdesign-vue-next'
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n({ useScope: 'global' })

const loading = ref(false)
const status = ref('status.checking')

async function checkStatus() {
  loading.value = true
  status.value = 'status.checking'
  try {
    const response = await fetch('/api/health', { cache: 'no-store' })
    if (!response.ok) throw new Error('Health request failed')
    const result = await response.json()
    status.value = result.status === 'ok' ? 'status.online' : 'status.unexpected'
  } catch {
    status.value = 'status.unavailable'
  } finally {
    loading.value = false
  }
}

onMounted(checkStatus)
</script>

<template>
  <section class="intro">
    <h1>{{ t('status.title') }}</h1>
  </section>
  <Card :title="t('status.api')">
    <p role="status">{{ t(status) }}</p>
    <Button variant="outline" :loading="loading" @click="checkStatus">{{
      t('status.retry')
    }}</Button>
  </Card>
</template>
