<script setup>
import { milestoneActions } from '@/utils/milestoneActions.js'
import { dialogLock } from '@/composables/useSubmission.js'
import { dateFromUnixSeconds, formatUnixSeconds } from '@/utils/dateTime.js'
import { toAmount } from '@/utils/inputs.js'
import ExplorerLink from '@/components/common/ExplorerLink.vue'
import HashValue from '@/components/common/HashValue.vue'
import TermsFields from './TermsFields.vue'
import { BrowserProvider, ZeroHash, formatEther } from 'ethers'
import { computed, reactive, shallowRef, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import {
  WalletIcon,
  FileExportIcon,
  FileSearchIcon,
  CheckCircleIcon,
  ErrorCircleIcon,
} from 'tdesign-icons-vue-next'
import { useSidebarStore } from '@/stores/sidebar.js'
import ChangeOrders from './ChangeOrders.vue'
import ActivityHistory from './ActivityHistory.vue'
import { activityHistory } from '@/utils/activity.js'
import { listActivity } from '@/api/content.js'
import { emptyTerms, resolveTerms } from '@/utils/terms.js'
import { useDapp } from '@/composables/useDapp.js'
import TermDetails from './TermDetails.vue'
import { chainId, readSettlement, states } from '@/contracts/milelock.js'

const tab = defineModel('tab', { type: String, required: true })
const props = defineProps({
  termsData: { type: Object, default: null },
  project: { type: Object, required: true },
  milestone: { type: Object, required: true },
  role: { type: String, required: true },
  accepted: Boolean,
  enabled: Boolean,
  busy: Boolean,
  status: { type: String, default: '' },
  activeAction: { type: String, default: null },
})
const emit = defineEmits(['execute', 'save-terms', 'save-activity'])
const { t, locale } = useI18n({ useScope: 'global' })
const { deployment, account, wallet } = useDapp()
const sidebar = useSidebarStore()
const activity = shallowRef([])
const settlement = shallowRef(null)
const history = computed(() => activityHistory(activity.value, props.milestone.deliveryHash))
const activityFailed = ref(false)
const activityLoading = ref(false)
const termsLoading = computed(() => props.enabled && props.role !== 'viewer' && !props.termsData)
const loading = computed(() =>
  props.tab === 'delivery'
    ? activityLoading.value
    : props.tab === 'disputes'
      ? termsLoading.value || activityLoading.value
      : termsLoading.value,
)
const records = computed(() => props.termsData?.records ?? resolveTerms(props.milestone, []))
watch(
  [() => props.milestone, () => props.enabled, () => props.role, account, deployment],
  async ([milestone, enabled, role, , manifest], _, onCleanup) => {
    let stale = false
    onCleanup(() => {
      stale = true
    })
    activity.value = []
    settlement.value = null
    activityFailed.value = false
    activityLoading.value = false
    if (!enabled || role === 'viewer' || !manifest) return
    activityLoading.value = true
    try {
      const params = {
        chain_id: Number(chainId),
        registry: manifest.contracts.ProjectRegistry,
        project_id: String(milestone.projectId),
        milestone_id: String(milestone.id),
      }
      const actions = await listActivity(params)
      if (stale) return
      activity.value = actions
      if (Number(milestone.state) === states.settled) {
        const finalAction = history.value.entries.findLast(({ kind }) =>
          ['approval', 'ruling'].includes(kind),
        )
        if (finalAction) {
          const provider = new BrowserProvider(wallet, Number(chainId))
          const result = await readSettlement(
            provider,
            manifest.contracts,
            milestone,
            finalAction,
          ).catch(() => null)
          if (!stale) settlement.value = result
        }
      }
    } catch {
      if (!stale) activityFailed.value = true
    } finally {
      if (!stale) activityLoading.value = false
    }
  },
  { immediate: true },
)
const selected = ref('')
const formRef = ref(null)
const proposal = shallowRef(null)
const terms = ref(emptyTerms())
const share = ref(null)
const delivery = reactive({ summary: '', links: '' })
const evidence = reactive({ summary: '', links: '' })
const rework = reactive({ summary: '' })
const award = reactive({ amount: '', summary: '' })
watch([() => props.milestone, account, () => props.enabled], () => {
  selected.value = ''
  share.value = null
  for (const form of [delivery, evidence, rework, award])
    for (const key of Object.keys(form)) form[key] = ''
})
const requiredRule = computed(() => [{ required: true, message: t('form.required') }])
const state = computed(() => Number(props.milestone.state))
const steps = computed(() => [
  { state: states.open, icon: WalletIcon },
  { state: states.funded, icon: FileExportIcon },
  state.value === states.disputed
    ? { state: states.disputed, icon: ErrorCircleIcon }
    : { state: states.submitted, icon: FileSearchIcon },
  { state: states.settled, icon: CheckCircleIcon },
])
const alreadyDelivered = computed(() => props.milestone.deliveryHash !== ZeroHash)
const canDispute = computed(
  () => alreadyDelivered.value && [states.submitted, states.funded].includes(state.value),
)
const forms = { delivery, rework, evidence, ruling: award }
const labels = computed(() => ({
  fund: t('work.fund', { amount: formatEther(props.milestone.amount) }),
  delivery: t('work.submit'),
  approval: t('work.approve'),
  rework: t('work.rework'),
  evidence: t(canDispute.value ? 'work.openDispute' : 'work.submitEvidence'),
  ruling: t('work.rule'),
  change_order: t('work.propose'),
  apply: t('work.applyChange'),
}))
const actions = computed(() =>
  milestoneActions(
    tab.value,
    props.role,
    props.milestone,
    props.enabled && props.accepted && !loading.value,
  ).map((id) => ({ id, label: labels.value[id], secondary: id === 'rework' })),
)
const dialogOpen = computed(() => Boolean(selected.value))
const form = computed(() => forms[selected.value])
const payout = computed(() =>
  selected.value === 'approval' ? props.milestone.balance : share.value,
)
const payment = computed(() =>
  selected.value === 'fund'
    ? props.milestone.amount
    : selected.value === 'apply'
      ? proposal.value?.amount
      : null,
)
const activitySteps = computed(() =>
  [
    { tab: 'delivery', kinds: ['delivery', 'rework', 'approval'] },
    { title: t('detail.evidence'), tab: 'disputes', kinds: ['evidence'] },
    { title: t('detail.ruling'), tab: 'disputes', kinds: ['ruling'] },
  ]
    .filter((group) => group.tab === tab.value)
    .flatMap((group) =>
      history.value.entries
        .filter((entry) => group.kinds.includes(entry.kind))
        .map((entry) => ({ ...entry, heading: group.title })),
    ),
)

function open(id) {
  if (props.busy || !actions.value.some((action) => action.id === id)) return
  if (id === 'change_order')
    terms.value = {
      ...emptyTerms(),
      amount: formatEther(props.milestone.amount),
      dueAt: dateFromUnixSeconds(props.milestone.dueAt),
      ...records.value.current.fields,
      reason: '',
    }
  share.value = null
  selected.value = id
}
function reviewChange(record, amount) {
  if (props.busy) return
  proposal.value = { id: record.id, amount }
  selected.value = 'apply'
}
function close() {
  if (props.busy) return
  selected.value = ''
  share.value = null
}
function submit({ validateResult }) {
  if (props.busy || validateResult !== true || share.value !== null) return
  if (selected.value === 'change_order') emit('save-terms', terms.value, props.milestone)
  else if (selected.value === 'ruling') {
    try {
      share.value = toAmount(award.amount, 0n, props.milestone.balance)
    } catch (error) {
      MessagePlugin.warning(t(error.message))
    }
  } else if (form.value)
    emit('save-activity', selected.value, form.value, props.milestone, canDispute.value)
}
function confirm() {
  if (props.busy || !selected.value) return
  const { id, version, amount } = props.milestone
  if (selected.value === 'fund')
    emit('execute', ({ escrow }) => escrow.fund(id, version, { value: amount }), { action: 'fund' })
  else if (selected.value === 'apply') {
    const change = proposal.value
    emit('execute', ({ changes }) => changes.applyChange(change.id, { value: change.amount }), {
      action: 'apply:' + change.id,
    })
  } else if (selected.value === 'approval') emit('save-activity', 'approval', {}, props.milestone)
  else if (selected.value === 'ruling' && share.value !== null)
    emit('save-activity', 'ruling', award, props.milestone)
  else formRef.value?.submit()
}
defineExpose({ actions, open, dialogOpen })
</script>

<template>
  <section class="milestone-detail">
    <div class="milestone-summary">
      <h3 v-if="records.name">{{ records.name }}</h3>
      <t-tag
        :theme="
          state === states.disputed ? 'danger' : state === states.settled ? 'success' : 'primary'
        "
        variant="light"
        >{{ t('work.states.' + state) }}</t-tag
      >
      <span class="numeric">{{ t('work.version', { version: String(milestone.version) }) }}</span>
    </div>
    <dl class="metrics">
      <div>
        <dt>{{ t('work.amount') }}</dt>
        <dd class="numeric amount">{{ formatEther(milestone.amount) }} <small>ETH</small></dd>
      </div>
      <div>
        <dt>{{ t('work.held') }}</dt>
        <dd class="numeric amount">{{ formatEther(milestone.balance) }} <small>ETH</small></dd>
      </div>
      <div>
        <dt>{{ t('work.deadline') }}</dt>
        <dd class="numeric">{{ formatUnixSeconds(milestone.dueAt, locale) }}</dd>
      </div>
    </dl>
    <section v-if="state === states.settled && !activityLoading && enabled && role !== 'viewer'">
      <h3>{{ t('detail.allocation') }}</h3>
      <dl v-if="settlement" class="metrics">
        <div>
          <dt>{{ t('work.roles.client') }}</dt>
          <dd class="numeric amount">{{ formatEther(settlement.client) }} <small>ETH</small></dd>
        </div>
        <div>
          <dt>{{ t('work.roles.freelancer') }}</dt>
          <dd class="numeric amount">
            {{ formatEther(settlement.freelancer) }} <small>ETH</small>
          </dd>
        </div>
      </dl>
      <t-alert v-else theme="warning" :message="t('activity.settlementUnavailable')" />
    </section>
    <details class="verification">
      <summary>{{ t('detail.verification') }}</summary>
      <p>{{ t('work.scopeHash') }}</p>
      <HashValue :value="milestone.scopeHash" />
      <template v-if="alreadyDelivered"
        ><p>{{ t('work.deliveryHash') }}</p>
        <HashValue :value="milestone.deliveryHash"
      /></template>
      <template v-if="termsData?.creationHash"
        ><HashValue :value="termsData.creationHash" /><ExplorerLink
          :value="termsData.creationHash"
          >{{ t('ui.creationTx') }}</ExplorerLink
        ></template
      >
      <ExplorerLink
        v-else-if="deployment && !termsLoading"
        address
        read-contract
        :value="deployment.contracts.ProjectRegistry"
        >{{ t('deployment.contracts.ProjectRegistry') }}</ExplorerLink
      >
    </details>
    <t-tabs v-model="tab" class="milestone-tabs">
      <t-tab-panel :disabled="busy" value="terms" :label="t('ui.termDetails')" />
      <t-tab-panel :disabled="busy" value="delivery" :label="t('ui.deliveryReview')" />
      <t-tab-panel :disabled="busy" value="changes" :label="t('work.changeOrders')" />
      <t-tab-panel :disabled="busy" value="disputes" :label="t('ui.disputes')" />
    </t-tabs>
    <t-steps
      v-if="tab === 'terms'"
      :current="steps.findIndex((step) => step.state === state)"
      readonly
      :layout="sidebar.isMobile ? 'vertical' : 'horizontal'"
      class="progress"
    >
      <t-step-item
        v-for="step in steps"
        :key="step.state"
        :title="t('work.states.' + step.state)"
        :content="t('ui.stepHints.' + step.state)"
        :status="step.state === states.disputed ? 'error' : 'default'"
      >
        <template #icon><component :is="step.icon" size="22px" /></template>
      </t-step-item>
    </t-steps>
    <t-skeleton
      v-if="loading"
      theme="paragraph"
      animation="gradient"
      role="status"
      :aria-label="t('ui.loading')"
    />
    <t-alert
      v-else-if="termsData?.failed && tab !== 'delivery'"
      theme="warning"
      :message="t('terms.unavailable')"
    />
    <details v-if="tab === 'disputes' && !loading" class="reference">
      <summary>{{ t('terms.current') }}</summary>
      <TermDetails class="reference-card" compact :record="records.current" />
    </details>
    <template v-if="tab === 'terms' && !loading">
      <TermDetails compact :title="t('terms.current')" :record="records.current" />
      <t-collapse v-if="milestone.version > 1n">
        <t-collapse-panel :header="t('terms.history')" value="history">
          <t-paragraph v-if="BigInt(records.history.length) < milestone.version - 1n">{{
            t('terms.partial')
          }}</t-paragraph>
          <div v-for="record in records.history" :key="String(record.version)">
            <TermDetails
              :record="record"
              :title="t('work.version', { version: String(record.version) })"
            /></div></t-collapse-panel
      ></t-collapse>
    </template>
    <div v-if="!loading && (tab === 'delivery' || tab === 'disputes')" class="history">
      <t-alert v-if="activityFailed" theme="warning" :message="t('activity.unavailable')" />
      <template v-else>
        <ActivityHistory :entries="activitySteps" :settlement="settlement" />
        <t-alert
          v-if="
            tab === 'delivery' &&
            alreadyDelivered &&
            !history.current &&
            !(role === 'client' && state === states.submitted)
          "
          theme="warning"
          :message="t('detail.missingDelivery')"
        />
        <t-empty
          v-if="!(tab === 'delivery' && alreadyDelivered) && !activitySteps.length"
          size="small"
          :title="t(tab === 'delivery' ? 'ui.noDelivery' : 'ui.noDispute')"
        />
      </template>
      <t-alert
        v-if="tab === 'delivery' && role === 'client' && state === states.submitted"
        :theme="history.current ? 'info' : 'warning'"
        :message="
          history.current
            ? t('activity.review', { version: history.current.version })
            : t('activity.legacy')
        "
      />
    </div>
    <ChangeOrders
      v-if="tab === 'changes' && !loading"
      :records="records"
      :project="project"
      :milestone="milestone"
      :role="role"
      :enabled="actions.length > 0"
      :busy="busy"
      :active-action="activeAction"
      @apply="reviewChange"
      @execute="(operation, options) => emit('execute', operation, options)"
    />
    <t-dialog
      v-bind="dialogLock(busy)"
      :visible="dialogOpen"
      :cancel-btn="busy ? null : t('dashboard.cancel')"
      width="min(520px,94vw)"
      :confirm-btn="{
        content: t(selected === 'ruling' && share === null ? 'detail.review' : 'detail.confirm'),
        loading: busy,
      }"
      @close="close"
      @confirm="confirm"
    >
      <template #header
        ><span class="numeric eth-amount">{{ labels[selected] }}</span></template
      >
      <t-alert v-if="busy && status" theme="info" :message="status" />
      <t-form
        v-if="selected === 'change_order'"
        ref="formRef"
        :disabled="busy"
        label-align="top"
        :data="terms"
        @submit="submit"
        ><TermsFields v-model="terms" change
      /></t-form>
      <t-form
        v-else-if="form && share === null"
        ref="formRef"
        :disabled="busy"
        label-align="top"
        :data="form"
        @submit="submit"
      >
        <t-form-item v-if="selected === 'ruling'" name="amount" :rules="requiredRule"
          ><template #label
            ><span class="numeric">{{
              t('work.freelancerShare', { amount: formatEther(milestone.balance) })
            }}</span></template
          ><t-input v-model="form.amount" maxlength="80" :input-props="{ inputmode: 'decimal' }"
        /></t-form-item>
        <t-form-item :label="t('activity.' + selected)" name="summary" :rules="requiredRule"
          ><t-textarea
            v-model="form.summary"
            :autosize="{ minRows: 3, maxRows: 6 }"
            maxlength="4000"
        /></t-form-item>
        <t-form-item
          v-if="selected === 'delivery' || selected === 'evidence'"
          :label="t('terms.links')"
          name="links"
          ><t-textarea v-model="form.links" maxlength="2000"
        /></t-form-item>
      </t-form>
      <template v-else-if="dialogOpen">
        <strong class="reason">{{
          records.name || t('work.milestoneNumber', { id: String(milestone.id) })
        }}</strong>
        <p v-if="selected === 'apply'" class="numeric">
          {{ t('work.proposalNumber', { id: String(proposal.id) }) }}
        </p>
        <p v-if="payment !== null" class="numeric eth-amount">
          {{ t(selected === 'apply' ? 'terms.topUp' : 'work.amount') }} ·
          {{ formatEther(payment) }} ETH
        </p>
        <template v-if="payout !== null">
          <dl class="metrics">
            <div>
              <dt>{{ t('work.roles.client') }}</dt>
              <dd class="numeric amount">
                {{ formatEther(milestone.balance - payout) }} <small>ETH</small>
              </dd>
            </div>
            <div>
              <dt>{{ t('work.roles.freelancer') }}</dt>
              <dd class="numeric amount">{{ formatEther(payout) }} <small>ETH</small></dd>
            </div>
          </dl>
          <HashValue v-if="selected === 'approval'" :value="milestone.deliveryHash" />
          <template v-else
            ><p class="reason">{{ award.summary }}</p>
            <t-button variant="text" :disabled="busy" @click="share = null">{{
              t('ui.edit')
            }}</t-button></template
          >
        </template>
        <t-alert
          v-if="(payment !== null && payment > 0n) || payout !== null"
          class="transfer-warning"
          theme="warning"
          :message="t('detail.transfer')"
        />
      </template>
    </t-dialog>
  </section>
</template>
<style scoped>
.milestone-tabs {
  position: sticky;
  /* Offset the scrollable drawer body’s top padding. */
  top: calc(-1 * var(--td-comp-paddingTB-l));
  z-index: 2;
  background: var(--td-bg-color-container);
  margin-block: 16px;
}
@media (max-width: 480px) {
  .milestone-tabs {
    --td-comp-paddingLR-m: 6px;
    --td-comp-paddingLR-s: 4px;
  }
}
.milestone-detail {
  color: var(--td-text-color-primary);
}
.progress {
  padding-block: 8px 24px;
}
.progress :deep(.t-steps-item__icon) {
  display: flex;
  align-items: center;
  height: 24px;
}
.progress :deep(.t-steps-item__description) {
  color: var(--td-text-color-secondary);
  font-size: 12px;
  line-height: 20px;
}
.progress :deep(.t-steps-item__title) {
  color: var(--td-text-color-primary);
  font-weight: 600;
}
.progress :deep(.t-steps-item--process .t-steps-item__title) {
  color: var(--td-brand-color);
}

.milestone-detail h3 {
  font-size: 16px;
  margin: 0;
  overflow-wrap: anywhere;
}
.milestone-summary {
  display: flex;
  align-items: center;
  gap: 8px 12px;
  flex-wrap: wrap;
}
.metrics {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 125px), 1fr));
  margin: 12px 0;
  gap: 12px;
  padding: 14px;
  background: var(--td-bg-color-secondarycontainer);
  border-radius: var(--td-radius-medium);
}
.metrics dt {
  color: var(--td-text-color-secondary);
  font-size: 12px;
}
.metrics dd {
  margin: 4px 0 0;
  font-weight: 600;
  overflow-wrap: anywhere;
  line-height: 24px;
}
@media (max-width: 480px) {
  .metrics > div:last-child:nth-child(3) {
    grid-column: 1/-1;
  }
}

.amount {
  font-size: 20px;
}
.amount small {
  font-size: 12px;
  color: var(--td-text-color-secondary);
  font-weight: 500;
}
.milestone-summary .numeric {
  color: var(--td-text-color-secondary);
  font-size: 13px;
}
.history {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 20px;
}
.reference {
  margin-bottom: 20px;
}
.reference summary,
.verification summary {
  cursor: pointer;
  color: var(--td-brand-color);
}
.reference-card {
  margin-top: 10px;
  padding: 16px;
  background: var(--td-bg-color-secondarycontainer);
  border-radius: var(--td-radius-medium);
}
.milestone-detail > :deep(.t-alert) {
  margin-bottom: 16px;
}
.verification p {
  margin: 8px 0 2px;
}
.transfer-warning {
  margin-top: 12px;
}
.milestone-detail :deep(.t-collapse) {
  margin-top: 16px;
}
.reason {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
</style>
