<script setup>
import HashValue from '@/components/common/HashValue.vue'
import { formatEther } from 'ethers'
import { useI18n } from 'vue-i18n'
import { formatUnixSeconds } from '@/utils/dateTime.js'
defineProps({
  compact: Boolean,
  record: { type: Object, default: null },
  name: { type: String, default: '' },
})
const { t, locale } = useI18n()
</script>
<template>
  <div class="details">
    <template v-if="record">
      <p v-if="!compact" class="numeric">
        {{ formatEther(record.amount) }} ETH · {{ formatUnixSeconds(record.dueAt, locale) }}
      </p>
      <t-tag
        :theme="
          record.status === 'verified'
            ? 'success'
            : record.status === 'mismatch'
              ? 'danger'
              : 'default'
        "
        >{{ t('terms.' + record.status) }}</t-tag
      >
      <template v-if="record.fields">
        <h4 v-if="name">{{ name }}</h4>
        <dl
          v-for="field in ['reason', 'scope', 'acceptance', 'links'].filter(
            (key) => record.fields[key],
          )"
          :key="field"
        >
          <dt>{{ t('terms.' + field) }}</dt>
          <dd>{{ record.fields[field] }}</dd>
        </dl>
      </template>
      <details v-if="!compact && record.scopeHash">
        <summary>{{ t('work.scopeHash') }}</summary>
        <HashValue :value="record.scopeHash" />
      </details>
    </template>
    <t-paragraph v-else>{{ t('terms.missing') }}</t-paragraph>
  </div>
</template>
<style scoped>
.details {
  color: var(--td-text-color-primary);
  overflow-wrap: anywhere;
}
dt {
  font-weight: 600;
}
dd {
  white-space: pre-wrap;
  margin: 4px 0;
}
summary {
  cursor: pointer;
  margin-block: 8px;
  color: var(--td-text-color-secondary);
}
</style>
