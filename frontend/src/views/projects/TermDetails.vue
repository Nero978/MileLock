<script setup>
import HashValue from '@/components/common/HashValue.vue'
import { formatEther } from 'ethers'
import { useI18n } from 'vue-i18n'
import { formatUnixSeconds } from '@/utils/dateTime.js'
defineProps({
  compact: Boolean,
  record: { type: Object, default: null },
  title: { type: String, default: '' },
})
const { t, locale } = useI18n()
</script>
<template>
  <div class="details">
    <template v-if="record">
      <div class="term-heading">
        <h3 v-if="title" class="numeric">{{ title }}</h3>
        <t-tag
          variant="light"
          :theme="
            record.status === 'verified'
              ? 'success'
              : record.status === 'mismatch'
                ? 'danger'
                : 'default'
          "
          >{{ t('terms.' + record.status) }}</t-tag
        >
      </div>
      <div v-if="!compact" class="numeric facts">
        <strong>{{ formatEther(record.amount) }} ETH</strong>
        <span>{{ formatUnixSeconds(record.dueAt, locale) }}</span>
      </div>
      <template v-if="record.fields">
        <dl
          v-for="field in ['scope', 'acceptance', 'links', 'reason'].filter(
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
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 14px;
  overflow-wrap: anywhere;
  color: var(--td-text-color-primary);
}
.term-heading,
.facts {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px 12px;
}
h3,
dl,
dd {
  margin: 0;
}
h3 {
  font-size: 16px;
}
.facts {
  color: var(--td-text-color-secondary);
  font-size: 13px;
}
.facts strong {
  font-size: 16px;
  color: var(--td-text-color-primary);
}
dt,
summary {
  color: var(--td-text-color-secondary);
  font-size: 13px;
}
dd {
  white-space: pre-wrap;
  line-height: 1.6;
  margin-top: 4px;
}
summary {
  cursor: pointer;
}
details[open] summary {
  margin-bottom: 8px;
}
</style>
