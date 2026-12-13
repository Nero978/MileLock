<script setup>
import HashValue from '@/components/common/HashValue.vue'
import WalletAddress from '@/components/common/WalletAddress.vue'
import ExplorerLink from '@/components/common/ExplorerLink.vue'
import { formatEther } from 'ethers'
import { useI18n } from 'vue-i18n'
defineProps({
  title: { type: String, required: true },
  entries: { type: Array, required: true },
  settlement: { type: Object, default: null },
})
const { t } = useI18n()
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
    <h3>{{ title }}</h3>
    <article v-for="entry in entries" :key="entry.tx">
      <t-space align="center" break-line>
        <strong
          >{{ t('activity.' + entry.kind)
          }}<span v-if="entry.kind === 'delivery'" class="numeric">
            v{{ entry.version }}</span
          ></strong
        >
        <t-tag v-if="entry.valid" :theme="entry.anchored ? 'success' : 'primary'">{{
          t(entry.anchored ? 'terms.verified' : 'activity.bound')
        }}</t-tag>
        <t-tag v-else theme="danger">{{ t('activity.mismatch') }}</t-tag>
        <ExplorerLink :value="entry.tx"></ExplorerLink>
      </t-space>
      <div>
        <WalletAddress :address="entry.author" />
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
  </section>
</template>
<style scoped>
.activity {
  overflow-wrap: anywhere;
}
article {
  border-top: 1px solid var(--td-component-border);
  padding-block: 16px;
}
summary {
  cursor: pointer;
  color: var(--td-text-color-secondary);
  font-size: 12px;
}
p {
  white-space: pre-wrap;
  margin: 8px 0;
}
a {
  color: var(--td-brand-color);
}
</style>
