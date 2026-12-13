<script setup>
import { computed, h, ref } from 'vue'
import { formatEther } from 'ethers'
import { useI18n } from 'vue-i18n'
import {
  CheckCircleIcon,
  EditIcon,
  ErrorCircleIcon,
  FileAddIcon,
  FileExportIcon,
  FileSearchIcon,
  JumpIcon,
  RefreshIcon,
  RollbackIcon,
  WalletIcon,
} from 'tdesign-icons-vue-next'
import { useSidebarStore } from '@/stores/sidebar.js'
import { useProjectTimeline } from '@/composables/useProjectTimeline.js'
import { getProjectTimeline } from '@/api/projects.js'
import UserIdentity from '@/components/common/UserIdentity.vue'
import { chainId, explorer } from '@/contracts/milelock.js'
import { formatUnixSeconds } from '@/utils/dateTime.js'

const emit = defineEmits(['open-milestone'])
const props = defineProps({
  registry: { type: String, required: true },
  projectId: { type: String, required: true },
  participants: { type: Object, required: true },
  milestoneTerms: { type: Map, required: true },
})
const { t, locale } = useI18n()
const sidebar = useSidebarStore()
const descriptionLayout = computed(() => ({
  column: 1,
  size: 'small',
  itemLayout: sidebar.isMobile ? 'vertical' : 'horizontal',
  labelStyle: {
    color: 'var(--td-text-color-secondary)',
    width: sidebar.isMobile ? 'auto' : '112px',
  },
}))
const { entries, next, indexedThrough, loading, failed, syncState, retryIn, load } =
  useProjectTimeline(props, (registry, projectId, before, refresh) =>
    getProjectTimeline(String(chainId), registry, projectId, before, refresh),
  )
const loadingMore = ref(false)
async function loadMore() {
  loadingMore.value = true
  try {
    await load(next.value)
  } finally {
    loadingMore.value = false
  }
}
const notice = computed(() => {
  if (failed.value) return 'unavailable'
  return ['failed', 'partial', 'delayed', 'unconfigured'].includes(syncState.value)
    ? syncState.value
    : 'finality'
})
const nicknames = computed(
  () =>
    new Map(
      Object.values(props.participants).map((person) => [
        person.wallet_address.toLowerCase(),
        person.nickname,
      ]),
    ),
)
const milestoneNames = computed(() => {
  const names = new Map()
  for (const [id, data] of props.milestoneTerms) {
    if (data.records?.name) names.set(String(id), data.records.name)
  }
  for (const entry of entries.value) {
    if (entry.milestone_id && entry.content?.fields.name)
      names.set(entry.milestone_id, entry.content.fields.name)
  }
  return names
})
const contentFields = {
  scope: 'terms.scope',
  acceptance: 'terms.acceptance',
  reason: 'terms.reason',
  summary: 'timeline.description',
  notes: 'timeline.notes',
  links: 'terms.links',
}
const eventStyles = {
  ProjectCreated: ['primary', FileAddIcon],
  ProjectAccepted: ['success', CheckCircleIcon],
  TermsRecorded: ['primary', FileAddIcon],
  Funded: ['success', WalletIcon],
  Delivered: ['primary', FileExportIcon],
  ReworkRequested: ['warning', RollbackIcon],
  Settled: ['success', WalletIcon],
  Proposed: ['warning', EditIcon],
  ApprovalSet: ['warning', EditIcon],
  Applied: ['success', CheckCircleIcon],
  DisputeOpened: ['danger', ErrorCircleIcon],
  EvidenceSubmitted: ['warning', FileSearchIcon],
  RulingIssued: ['danger', FileSearchIcon],
}
const events = computed(() =>
  entries.value.map((entry) => {
    const [theme, icon] = eventStyles[entry.kind] ?? ['primary', FileAddIcon]
    const fields = Object.entries(contentFields).filter(([field]) => entry.content?.fields[field])
    return { ...entry, theme, fields, dot: () => h(icon, { size: '18px', class: theme }) }
  }),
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
  <section :aria-label="t('timeline.title')">
    <div class="tab-actions timeline-toolbar">
      <div class="sync" role="status">
        <t-loading v-if="syncState === 'running'" size="small" :text="t('timeline.running')" />
        <template v-if="indexedThrough != null">
          <t-badge
            v-if="syncState !== 'running'"
            dot
            show-zero
            :color="notice === 'finality' ? 'var(--td-success-color)' : 'var(--td-warning-color)'"
          />
          <span class="numeric">{{ t('timeline.indexedThrough', { block: indexedThrough }) }}</span>
        </template>
      </div>
      <t-button
        theme="primary"
        variant="text"
        :loading="loading && !loadingMore"
        :disabled="loading || syncState === 'running' || retryIn > 0"
        @click="load()"
      >
        <template #icon><RefreshIcon /></template>
        {{ t('timeline.refresh') }}<span v-if="retryIn" class="numeric"> ({{ retryIn }}s)</span>
      </t-button>
    </div>
    <t-alert
      :theme="['failed', 'unavailable'].includes(notice) ? 'warning' : 'info'"
      :message="t('timeline.' + notice)"
    />
    <t-skeleton
      v-if="loading && !events.length"
      theme="paragraph"
      animation="gradient"
      class="timeline"
    />
    <t-empty
      v-else-if="!events.length && !failed && syncState === 'idle'"
      size="small"
      :title="t(indexedThrough == null ? 'timeline.pending' : 'timeline.empty')"
    />
    <t-timeline v-if="events.length" class="timeline" mode="same">
      <t-timeline-item
        v-for="entry in events"
        :key="entry.tx_hash + ':' + entry.log_index"
        :dot="entry.dot"
      >
        <article class="event">
          <header class="event-header">
            <t-tag :theme="entry.theme" variant="light">{{
              t('timeline.events.' + entry.kind)
            }}</t-tag>
            <t-button
              v-if="entry.milestone_id"
              class="milestone-link"
              theme="primary"
              variant="text"
              size="small"
              aria-haspopup="dialog"
              @click="emit('open-milestone', entry.milestone_id)"
              ><span class="numeric">
                {{
                  milestoneNames.get(entry.milestone_id)
                    ? milestoneNames.get(entry.milestone_id) + ' #' + entry.milestone_id
                    : t('work.milestoneNumber', { id: entry.milestone_id })
                }} </span
              ><template #suffix><ChevronRightIcon /></template
            ></t-button>
            <span v-if="entry.proposal_id" class="numeric">{{
              t('timeline.proposal', { id: entry.proposal_id })
            }}</span>
            <time class="numeric" :datetime="new Date(entry.block_time * 1000).toISOString()">
              {{ formatUnixSeconds(entry.block_time, locale) }}
            </time>
          </header>
          <t-descriptions v-bind="descriptionLayout">
            <t-descriptions-item v-if="entry.actor" :label="t('timeline.actor')">
              <UserIdentity
                :address="entry.actor"
                :nickname="nicknames.get(entry.actor.toLowerCase()) || ''"
                :lookup="false"
              />
            </t-descriptions-item>
            <t-descriptions-item v-if="entry.details.version" :label="t('timeline.version')"
              ><span class="numeric">V{{ entry.details.version }}</span></t-descriptions-item
            >
            <t-descriptions-item v-if="entry.details.amount != null" :label="t('timeline.amount')"
              ><strong class="numeric eth-amount"
                >{{ formatEther(entry.details.amount) }} ETH</strong
              ></t-descriptions-item
            >
            <t-descriptions-item
              v-if="entry.details.approved != null"
              :label="t('dashboard.status')"
              >{{
                t(entry.details.approved ? 'timeline.approved' : 'timeline.revoked')
              }}</t-descriptions-item
            >
            <t-descriptions-item
              v-if="entry.details.client_share != null"
              :label="t('work.roles.client')"
              ><strong class="numeric eth-amount"
                >{{ formatEther(entry.details.client_share) }} ETH</strong
              ></t-descriptions-item
            >
            <t-descriptions-item
              v-if="entry.details.freelancer_share != null"
              :label="t('work.roles.freelancer')"
              ><strong class="numeric eth-amount"
                >{{ formatEther(entry.details.freelancer_share) }} ETH</strong
              ></t-descriptions-item
            >
          </t-descriptions>
          <t-collapse v-if="entry.fields.length || entry.details.digest" borderless>
            <t-collapse-panel value="details" :header="t('timeline.details')">
              <t-descriptions v-bind="descriptionLayout">
                <t-descriptions-item
                  v-for="[field, label] in entry.fields"
                  :key="field"
                  :label="t(label)"
                >
                  <template v-if="field === 'links'">
                    <div
                      v-for="(link, index) in entry.content.fields.links.split(/\s+/)"
                      :key="index"
                    >
                      <t-link
                        v-if="safeLink(link)"
                        class="original"
                        theme="primary"
                        :href="link"
                        target="_blank"
                        rel="noopener noreferrer"
                        >{{ link }}</t-link
                      >
                      <span v-else>{{ link }}</span>
                    </div>
                  </template>
                  <span v-else class="original">{{ entry.content.fields[field] }}</span>
                </t-descriptions-item>
                <t-descriptions-item v-if="entry.details.digest" :label="t('timeline.digest')"
                  ><code>{{ entry.details.digest }}</code></t-descriptions-item
                >
              </t-descriptions>
            </t-collapse-panel>
          </t-collapse>
          <footer>
            <t-link
              theme="primary"
              :href="explorer + '/tx/' + entry.tx_hash"
              target="_blank"
              rel="noopener noreferrer"
            >
              {{ t('ui.explore') }}<template #suffixIcon><JumpIcon /></template>
            </t-link>
          </footer>
        </article>
      </t-timeline-item>
    </t-timeline>
    <div v-if="next" class="more">
      <t-button
        variant="outline"
        :loading="loadingMore"
        :disabled="loading || syncState === 'running'"
        @click="loadMore"
        >{{ t('timeline.more') }}</t-button
      >
    </div>
  </section>
</template>

<style scoped>
.timeline-toolbar,
.sync,
.event-header {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px 12px;
}
.sync {
  margin-right: auto;
  color: var(--td-text-color-secondary);
}
.timeline {
  margin-top: 24px;
  padding-inline-start: 6px;
  overflow-wrap: anywhere;
}
.timeline :deep(.t-timeline-item__dot--custom) {
  top: 3px;
}
.timeline :deep(.t-timeline-item__content) {
  min-width: 0;
}
.timeline :deep(.t-timeline-item__dot-content.primary) {
  color: var(--td-brand-color);
}
.timeline :deep(.t-timeline-item__dot-content.success) {
  color: var(--td-success-color);
}
.timeline :deep(.t-timeline-item__dot-content.warning) {
  color: var(--td-warning-color);
}
.timeline :deep(.t-timeline-item__dot-content.danger) {
  color: var(--td-error-color);
}
.milestone-link {
  max-width: 100%;
  height: auto;
  min-height: 24px;
  white-space: normal;
  text-align: left;
}
.milestone-link .numeric {
  overflow-wrap: anywhere;
}
.event {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 12px;
  padding-bottom: 28px;
  font-size: 14px;
}
time {
  margin-inline-start: auto;
  color: var(--td-text-color-secondary);
  font-size: 13px;
}
.original {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
footer {
  display: flex;
  justify-content: flex-end;
}
.more {
  text-align: center;
}
@media (max-width: 600px) {
  time {
    width: 100%;
  }
}
</style>
