<script setup>
import { formatEther } from 'ethers'
import { useProjectTimeline } from '@/composables/useProjectTimeline.js'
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
const { entries, next, indexedThrough, loading, failed, syncState, retryIn, load } =
  useProjectTimeline(props, (registry, projectId, before, refresh) =>
    getProjectTimeline(String(chainId), registry, projectId, before, refresh),
  )
const contentFields = {
  name: 'terms.name',
  scope: 'terms.scope',
  acceptance: 'terms.acceptance',
  reason: 'terms.reason',
  summary: 'timeline.description',
  notes: 'timeline.notes',
  links: 'terms.links',
}

const eventThemes = {
  Settled: 'success',
  Applied: 'success',
  ProjectAccepted: 'success',
  DisputeOpened: 'danger',
  ReworkRequested: 'warning',
  EvidenceSubmitted: 'warning',
}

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
    <t-space align="center" break-line>
      <t-button
        variant="outline"
        :loading="loading && !next"
        :disabled="loading || syncState === 'running' || retryIn > 0"
        @click="load()"
      >
        {{ t('timeline.refresh') }}<span v-if="retryIn" class="numeric"> ({{ retryIn }}s)</span>
      </t-button>
      <span v-if="indexedThrough != null" class="numeric">{{
        t('timeline.indexedThrough', { block: indexedThrough })
      }}</span>
      <t-loading
        v-if="syncState === 'running'"
        size="small"
        :text="t('timeline.running')"
        role="status"
      />
    </t-space>
    <t-paragraph>{{ t('timeline.finality') }}</t-paragraph>
    <t-alert v-if="failed" theme="warning" :message="t('timeline.unavailable')" />
    <t-alert
      v-else-if="['failed', 'partial', 'delayed', 'unconfigured'].includes(syncState)"
      :theme="syncState === 'failed' ? 'warning' : 'info'"
      :message="t('timeline.' + syncState)"
    />
    <t-empty
      v-else-if="!entries.length && !loading && syncState === 'idle'"
      size="small"
      :title="t(indexedThrough == null ? 'timeline.pending' : 'timeline.empty')"
    />
    <t-timeline v-if="entries.length" class="timeline">
      <t-timeline-item v-for="entry in entries" :key="entry.tx_hash + ':' + entry.log_index">
        <t-tag :theme="eventThemes[entry.kind] || 'primary'" variant="light">{{
          t('timeline.events.' + entry.kind)
        }}</t-tag>
        <div class="metadata">
          <t-space align="center" break-line>
            <time class="numeric" :datetime="new Date(entry.block_time * 1000).toISOString()">
              {{ formatUnixSeconds(entry.block_time, locale) }}
            </time>
            <WalletAddress v-if="entry.actor" :address="entry.actor" />
            <t-link
              theme="primary"
              :href="explorer + '/tx/' + entry.tx_hash"
              target="_blank"
              rel="noopener noreferrer"
            >
              {{ t('work.tx.explorer') }}
            </t-link>
          </t-space>
        </div>
        <p v-if="entry.milestone_id || entry.proposal_id" class="numeric">
          <span v-if="entry.milestone_id">{{
            t('work.milestoneNumber', { id: entry.milestone_id })
          }}</span>
          <span v-if="entry.proposal_id">
            · {{ t('timeline.proposal', { id: entry.proposal_id }) }}</span
          >
        </p>
        <p v-if="entry.details.version" class="numeric">
          {{ t('work.version', { version: entry.details.version }) }}
        </p>
        <p v-if="entry.details.amount" class="numeric eth-amount">
          {{ formatEther(entry.details.amount) }} ETH
        </p>
        <p v-if="entry.details.approved != null" class="numeric">
          {{ t(entry.details.approved ? 'timeline.approved' : 'timeline.revoked') }}
        </p>
        <p v-if="entry.details.freelancer_share != null" class="numeric">
          <template v-if="entry.details.client_share != null">
            {{ t('work.roles.client') }} {{ formatEther(entry.details.client_share) }} ETH ·
          </template>
          {{ t('work.roles.freelancer') }} {{ formatEther(entry.details.freelancer_share) }} ETH
        </p>
        <code v-if="entry.details.digest">{{ entry.details.digest }}</code>
        <t-descriptions v-if="entry.content" :column="1" size="small" table-layout="auto">
          <template v-for="(label, field) in contentFields" :key="field">
            <t-descriptions-item v-if="entry.content.fields[field]" :label="t(label)">
              <div v-if="field === 'links'">
                <div v-for="(link, index) in entry.content.fields.links.split(/\s+/)" :key="index">
                  <t-link
                    v-if="safeLink(link)"
                    theme="primary"
                    :href="link"
                    target="_blank"
                    rel="noopener noreferrer"
                    >{{ link }}</t-link
                  >
                  <span v-else>{{ link }}</span>
                </div>
              </div>
              <span v-else class="original">{{ entry.content.fields[field] }}</span>
            </t-descriptions-item>
          </template>
        </t-descriptions>
      </t-timeline-item>
    </t-timeline>
    <t-button
      v-if="next"
      variant="outline"
      :disabled="loading || syncState === 'running'"
      @click="load(next)"
    >
      {{ t('timeline.more') }}
    </t-button>
    <t-skeleton v-if="loading && !entries.length" theme="paragraph" animation="gradient" />
  </t-card>
</template>

<style scoped>
.timeline {
  margin-block: 1rem;
  overflow-wrap: anywhere;
}
.metadata {
  margin-top: 0.5rem;
  color: var(--td-text-color-secondary);
}
.original {
  white-space: pre-wrap;
}
.timeline :deep(.t-link) {
  white-space: normal;
  overflow-wrap: anywhere;
}
</style>
