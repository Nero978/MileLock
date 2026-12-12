<script setup>
import PageHeader from '../components/common/PageHeader.vue'
import { api } from '../api/client.js'
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'

const { t, locale } = useI18n({ useScope: 'global' })

const loading = ref(false)
const status = ref('')
const checked = ref(null)

async function checkStatus() {
  loading.value = true
  try {
    const { data: result } = await api.get('/health')
    status.value = result.status === 'ok' ? 'online' : 'unexpected'
  } catch {
    status.value = 'unavailable'
  } finally {
    checked.value = new Date()
    loading.value = false
  }
}

onMounted(checkStatus)
</script>

<template>
  <div class="shell status-page">
    <PageHeader :title="t('status.title')" />
    <t-card :title="t('status.api')">
      <t-space break-line align="center" role="status">
        <t-loading v-if="loading" size="small" />
        <template v-else-if="checked"
          ><t-tag
            :theme="
              status === 'online' ? 'success' : status === 'unexpected' ? 'warning' : 'danger'
            "
            >{{ t('status.' + status) }}</t-tag
          >
          <span class="numeric"
            >{{ t('ui.checked') }} · {{ checked.toLocaleString(locale) }}</span
          ></template
        >
        <t-button variant="outline" :loading="loading" @click="checkStatus">{{
          loading ? t('status.checking') : t('status.retry')
        }}</t-button></t-space
      >
    </t-card>
  </div>
</template>

<style scoped>
.status-page {
  padding-bottom: 4rem;
}
</style>
