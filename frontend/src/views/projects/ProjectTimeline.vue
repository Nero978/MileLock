<script setup>
import { formatEther } from 'ethers'
import { ref, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { getProjectTimeline } from '@/api/projects.js'
import WalletAddress from '@/components/common/WalletAddress.vue'
import { chainId, explorer } from '@/contracts/milelock.js'
import { formatUnixSeconds } from '@/utils/dateTime.js'

const props = defineProps({
  registry: { type: String, required: true },
  projectId: { type: String, required: true },
})
const { t, locale } = useI18n()
const entries = shallowRef([])
const next = ref(null)
const indexedThrough = ref(null)
const loading = ref(false)
const failed = ref(false)
const contentFields = {
  name: 'terms.name',
  scope: 'terms.scope',
  acceptance: 'terms.acceptance',
  reason: 'terms.reason',
  summary: 'timeline.description',
  notes: 'timeline.notes',
  links: 'terms.links',
}
let request = 0

async function load(before) {
  const id = ++request
  loading.value = true
  failed.value = false
  try {
    const page = await getProjectTimeline(String(chainId), props.registry, props.projectId, before)
    if (id !== request) return
    entries.value = before ? [...entries.value, ...page.items] : page.items
    next.value = page.next_cursor
    indexedThrough.value = page.indexed_through
  } catch {
    if (id === request) failed.value = true
  } finally {
    if (id === request) loading.value = false
  }
}

watch(
  [() => props.registry, () => props.projectId],
  () => {
    entries.value = []
    next.value = null
    indexedThrough.value = null
    void load()
  },
  { immediate: true },
)

function safeLink(value) {
  try {
    return ['http:', 'https:'].includes(new URL(value).protocol)
  } catch {
    return false
  }
}
</script>

<template>
  <t-card :title="t('timeline.title')">
    <p v-if="indexedThrough != null">
      {{ t('timeline.indexedThrough', { block: indexedThrough }) }}
    </p>
    <t-button variant="outline" :disabled="loading" @click="load()">
      {{ t('timeline.refresh') }}
    </t-button>
    <t-alert v-if="failed" theme="warning" :message="t('timeline.unavailable')" />
    <t-empty
      v-if="!entries.length && !loading && !failed"
      size="small"
      :title="t(indexedThrough == null ? 'timeline.pending' : 'timeline.empty')"
    />
    <ol v-if="entries.length" class="timeline">
      <li v-for="entry in entries" :key="entry.tx_hash + ':' + entry.log_index">
        <h3>{{ t('timeline.events.' + entry.kind) }}</h3>
        <t-space align="center" break-line>
          <time :datetime="new Date(entry.block_time * 1000).toISOString()">
            {{ formatUnixSeconds(entry.block_time, locale) }}
          </time>
          <WalletAddress v-if="entry.actor" :address="entry.actor" />
          <a :href="explorer + '/tx/' + entry.tx_hash" target="_blank" rel="noopener noreferrer">
            {{ t('work.tx.explorer') }}
          </a>
        </t-space>
        <p v-if="entry.milestone_id || entry.proposal_id">
          <span v-if="entry.milestone_id">{{
            t('work.milestoneNumber', { id: entry.milestone_id })
          }}</span>
          <span v-if="entry.proposal_id">
            · {{ t('timeline.proposal', { id: entry.proposal_id }) }}</span
          >
        </p>
        <p v-if="entry.details.version">
          {{ t('work.version', { version: entry.details.version }) }}
        </p>
        <p v-if="entry.details.amount">{{ formatEther(entry.details.amount) }} ETH</p>
        <p v-if="entry.details.approved != null">
          {{ t(entry.details.approved ? 'timeline.approved' : 'timeline.revoked') }}
        </p>
        <p v-if="entry.details.freelancer_share != null">
          <template v-if="entry.details.client_share != null">
            {{ t('work.roles.client') }} {{ formatEther(entry.details.client_share) }} ETH ·
          </template>
          {{ t('work.roles.freelancer') }} {{ formatEther(entry.details.freelancer_share) }} ETH
        </p>
        <code v-if="entry.details.digest">{{ entry.details.digest }}</code>
        <dl v-if="entry.content">
          <template v-for="(label, field) in contentFields" :key="field">
            <template v-if="entry.content.fields[field]">
              <dt>{{ t(label) }}</dt>
              <dd v-if="field === 'links'">
                <div v-for="(link, index) in entry.content.fields.links.split(/\s+/)" :key="index">
                  <a v-if="safeLink(link)" :href="link" target="_blank" rel="noopener noreferrer">{{
                    link
                  }}</a>
                  <span v-else>{{ link }}</span>
                </div>
              </dd>
              <dd v-else>{{ entry.content.fields[field] }}</dd>
            </template>
          </template>
        </dl>
      </li>
    </ol>
    <t-button v-if="next" variant="outline" :disabled="loading" @click="load(next)">
      {{ t('timeline.more') }}
    </t-button>
    <t-skeleton v-if="loading" theme="paragraph" animation="gradient" />
  </t-card>
</template>

<style scoped>
.timeline {
  list-style: none;
  padding: 0;
  overflow-wrap: anywhere;
}
.timeline li {
  border-top: 1px solid var(--td-component-border);
  padding-block: 0.75rem;
}
.timeline h3 {
  margin: 0 0 0.5rem;
}
.timeline dt {
  font-weight: 650;
}
.timeline dd {
  margin: 0 0 0.5rem;
  white-space: pre-wrap;
}
</style>
