<script setup>
import RecordSteps from './RecordSteps.vue'
import HashValue from '@/components/common/HashValue.vue'
import WalletAddress from '@/components/common/WalletAddress.vue'
import ExplorerLink from '@/components/common/ExplorerLink.vue'
import { formatEther } from 'ethers'
import { useI18n } from 'vue-i18n'
defineProps({
  entries: { type: Array, required: true },
  settlement: { type: Object, default: null },
})
const { t } = useI18n()
const activityEvents = {
  delivery: 'Delivered',
  rework: 'ReworkRequested',
  approval: 'Settled',
  evidence: 'EvidenceSubmitted',
  ruling: 'RulingIssued',
}
function safeLink(link) {
  try {
    return ['http:', 'https:'].includes(new URL(link).protocol)
  } catch {
    return false
  }
}
</script>
<template>
  <section v-if="entries.length" class="activity">
    <RecordSteps
      v-slot="{ record: entry, previous }"
      :records="entries"
      :event-kind="(entry) => activityEvents[entry.kind]"
      row-key="tx"
    >
      <h3 v-if="entry.heading && entry.heading !== previous?.heading">{{ entry.heading }}</h3>
      <article>
        <header>
          <strong
            >{{ t('activity.' + entry.kind)
            }}<span v-if="entry.kind === 'delivery'" class="numeric">
              v{{ entry.version }}</span
            ></strong
          >
          <t-tag
            v-if="entry.valid"
            variant="light"
            :theme="entry.anchored ? 'success' : 'primary'"
            >{{ t(entry.anchored ? 'terms.verified' : 'activity.bound') }}</t-tag
          >
          <t-tag v-else variant="light" theme="danger">{{ t('activity.mismatch') }}</t-tag>
        </header>
        <div class="meta">
          <WalletAddress :address="entry.author" />
          <ExplorerLink :value="entry.tx" />
        </div>
        <p v-if="entry.fields?.summary">{{ entry.fields.summary }}</p>
        <template v-if="entry.fields?.links">
          <div v-for="(link, i) in entry.fields.links.split(/\s+/)" :key="i">
            <a v-if="safeLink(link)" :href="link" target="_blank" rel="noopener noreferrer">{{
              link
            }}</a><span v-else>{{ link }}</span>
          </div></template
        >
        <p v-if="entry.fields?.notes">{{ entry.fields.notes }}</p>
        <details v-if="entry.digest">
          <summary>{{ t('detail.verification') }}</summary>
          <HashValue :value="entry.digest" /><HashValue :value="entry.tx" />
        </details>
        <p v-if="settlement?.tx === entry.tx" class="numeric">
          {{ t('work.roles.client') }} {{ formatEther(settlement.client) }} ETH ·
          {{ t('work.roles.freelancer') }} {{ formatEther(settlement.freelancer) }} ETH
        </p>
        <p v-else-if="entry.kind === 'approval' || entry.kind === 'ruling'">
          {{ t('activity.settlementUnavailable') }}
        </p>
      </article>
    </RecordSteps>
  </section>
</template>
<style scoped>
.activity {
  overflow-wrap: anywhere;
}
h3 {
  margin: 0 0 12px;
  font-size: 16px;
}
article {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 8px;
}
header,
.meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 12px;
}
.meta {
  justify-content: space-between;
}
details[open] summary {
  margin-bottom: 8px;
}
summary {
  cursor: pointer;
  color: var(--td-text-color-secondary);
  font-size: 12px;
}
p {
  white-space: pre-wrap;
  margin: 0;
  line-height: 1.6;
}
a {
  color: var(--td-brand-color);
}
</style>
