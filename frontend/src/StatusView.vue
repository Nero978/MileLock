<script setup>
import { Button, Card } from 'tdesign-vue-next'
import { onMounted, ref } from 'vue'

const loading = ref(false)
const status = ref('')

async function checkStatus() {
  loading.value = true
  status.value = 'Checking…'
  try {
    const response = await fetch('/api/health', { cache: 'no-store' })
    if (!response.ok) throw new Error('Health request failed')
    const result = await response.json()
    status.value = result.status === 'ok' ? 'Online' : 'Unexpected response'
  } catch {
    status.value = 'Unavailable'
  } finally {
    loading.value = false
  }
}

onMounted(checkStatus)
</script>

<template>
  <section class="intro">
    <h1>System status</h1>
  </section>
  <Card title="API">
    <p role="status">{{ status }}</p>
    <Button variant="outline" :loading="loading" @click="checkStatus">Check again</Button>
  </Card>
</template>
