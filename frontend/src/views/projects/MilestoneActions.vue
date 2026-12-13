<script setup>
import { BrowserProvider, ZeroHash, formatEther } from 'ethers'
import { computed, reactive, shallowRef, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import {
  WalletIcon,
  FileExportIcon,
  FileSearchIcon,
  CheckCircleIcon,
  ErrorCircleIcon,
  JumpIcon,
} from 'tdesign-icons-vue-next'
import { useSidebarStore } from '@/stores/sidebar.js'
import ChangeOrders from './ChangeOrders.vue'
import ActivityHistory from './ActivityHistory.vue'
import { activityHistory } from '@/utils/activity.js'
import { listActivity } from '@/api/content.js'
import { resolveTerms } from '@/utils/terms.js'
import { useDapp } from '@/composables/useDapp.js'
import TermDetails from './TermDetails.vue'
import { chainId, explorer, readSettlement, states } from '@/contracts/milelock.js'

const tab = defineModel('tab', { type: String, required: true })
const props = defineProps({
  termsData: { type: Object, default: null },
  project: { type: Object, required: true },
  milestone: { type: Object, required: true },
  role: { type: String, required: true },
  accepted: Boolean,
  enabled: Boolean,
  busy: Boolean,
  activeAction: { type: String, default: null },
})
const emit = defineEmits(['execute', 'save-terms', 'save-activity'])
const { t } = useI18n({ useScope: 'global' })
const { deployment, account, wallet } = useDapp()
const sidebar = useSidebarStore()
const explorerUrl = computed(() =>
  props.termsData?.creationHash
    ? explorer + '/tx/' + props.termsData.creationHash
    : explorer + '/address/' + deployment.value.contracts.ProjectRegistry + '#readContract',
)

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
const delivery = reactive({ summary: '', links: '' })
const evidence = reactive({ summary: '', links: '' })
const rework = reactive({ summary: '' })
const award = reactive({ amount: '', summary: '' })
watch([() => props.milestone, account, () => props.enabled], () => {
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
const participant = computed(() => ['client', 'freelancer'].includes(props.role))
const alreadyDelivered = computed(() => props.milestone.deliveryHash !== ZeroHash)
const canDispute = computed(
  () =>
    participant.value &&
    alreadyDelivered.value &&
    [states.submitted, states.funded].includes(state.value),
)
const canChange = computed(
  () =>
    participant.value &&
    !alreadyDelivered.value &&
    [states.open, states.funded].includes(state.value),
)

function escrowAction(method, ...args) {
  emit('execute', ({ escrow }) => escrow[method](props.milestone.id, ...args), { action: method })
}

function publish(kind, form, { validateResult }) {
  if (!props.busy && validateResult === true)
    emit('save-activity', kind, form, props.milestone, canDispute.value)
}
</script>

<template>
  <section class="milestone-detail">
    <div class="milestone-summary">
      <t-tag
        :theme="
          state === states.disputed ? 'danger' : state === states.settled ? 'success' : 'primary'
        "
        variant="light"
        >{{ t('work.states.' + state) }}</t-tag
      >
      <span class="numeric">{{ t('work.version', { version: String(milestone.version) }) }}</span>
      <t-link
        class="explorer-link"
        theme="primary"
        :disabled="termsLoading"
        :href="termsLoading ? undefined : explorerUrl"
        target="_blank"
        rel="noopener noreferrer"
        :title="
          termsLoading
            ? t('ui.loading')
            : t(termsData?.creationHash ? 'ui.creationTx' : 'deployment.contracts.ProjectRegistry')
        "
      >
        {{ t('ui.explore') }}<template #suffixIcon><JumpIcon /></template>
      </t-link>
    </div>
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
    <template v-if="tab === 'disputes' && !loading">
      <h3>{{ t('terms.current') }}</h3>
      <TermDetails :record="records.current" :name="records.name" />
    </template>
    <template v-if="tab === 'terms' && !loading">
      <h3>{{ t('terms.current') }}</h3>
      <TermDetails :record="records.current" :name="records.name" />
      <t-collapse v-if="milestone.version > 1n">
        <t-collapse-panel :header="t('terms.history')" value="history">
          <t-paragraph v-if="BigInt(records.history.length) < milestone.version - 1n">{{
            t('terms.partial')
          }}</t-paragraph>
          <div v-for="record in records.history" :key="String(record.version)">
            <h4>{{ t('work.version', { version: String(record.version) }) }}</h4>
            <TermDetails :record="record" :name="records.name" /></div></t-collapse-panel
      ></t-collapse>
      <dl class="detail-grid">
        <dt>{{ t('work.held') }}</dt>
        <dd class="numeric eth-amount">{{ formatEther(milestone.balance) }} ETH</dd>
      </dl></template
    >

    <dl v-if="tab === 'delivery' && alreadyDelivered" class="detail-grid">
      <dt>{{ t('work.deliveryHash') }}</dt>
      <dd class="wallet-address">{{ milestone.deliveryHash }}</dd>
    </dl>
    <template
      v-if="(tab === 'delivery' || tab === 'disputes') && !loading && enabled && role !== 'viewer'"
    >
      <t-alert v-if="activityFailed" theme="warning" :message="t('activity.unavailable')" />
      <ActivityHistory v-else :entries="history.entries" :settlement="settlement" />
    </template>
    <template v-if="tab === 'terms' && enabled && accepted && !loading">
      <div v-if="role === 'client' && state === states.open" class="workspace-actions">
        <t-button
          :loading="activeAction === 'fund'"
          :disabled="busy"
          @click="escrowAction('fund', milestone.version, { value: milestone.amount })"
        >
          {{ t('work.fund', { amount: formatEther(milestone.amount) }) }}
        </t-button>
      </div>
    </template>
    <template v-if="tab === 'delivery' && !loading">
      <t-empty
        v-if="
          !alreadyDelivered &&
          !history.entries.length &&
          !activityFailed &&
          !(enabled && accepted && role === 'freelancer' && state === states.funded)
        "
        size="small"
        :title="t('ui.noDelivery')"
      />
    </template>
    <template v-if="tab === 'delivery' && enabled && accepted && !loading">
      <t-form
        v-if="role === 'freelancer' && state === states.funded"
        :disabled="busy"
        class="workspace-form"
        label-align="top"
        :data="delivery"
        @submit="publish('delivery', delivery, $event)"
      >
        <t-form-item :label="t('activity.delivery')" name="summary" :rules="requiredRule">
          <t-textarea
            v-model="delivery.summary"
            :autosize="{ minRows: 2, maxRows: 6 }"
            maxlength="4000"
          />
        </t-form-item>
        <t-form-item :label="t('terms.links')" name="links"
          ><t-textarea
            v-model="delivery.links"
            maxlength="2000"
            :autosize="{ minRows: 1, maxRows: 4 }"
        /></t-form-item>
        <t-button :loading="activeAction === 'delivery'" type="submit" :disabled="busy">{{
          t('work.submit')
        }}</t-button>
      </t-form>
      <template v-if="role === 'client' && state === states.submitted && !loading">
        <t-alert
          :theme="history.current ? 'info' : 'warning'"
          :message="
            history.current
              ? t('activity.review', { version: history.current.version })
              : t('activity.legacy')
          "
        />
        <t-button
          :loading="activeAction === 'approval'"
          :disabled="busy"
          @click="emit('save-activity', 'approval', {}, milestone)"
          >{{ t('work.approve') }}</t-button
        >
        <t-form
          :disabled="busy"
          class="workspace-form"
          label-align="top"
          :data="rework"
          @submit="publish('rework', rework, $event)"
        >
          <t-form-item :label="t('activity.rework')" name="summary" :rules="requiredRule"
            ><t-textarea v-model="rework.summary" maxlength="4000"
          /></t-form-item>
          <t-button
            :loading="activeAction === 'rework'"
            type="submit"
            variant="outline"
            :disabled="busy"
            >{{ t('work.rework') }}</t-button
          >
        </t-form>
      </template>
    </template>
    <template v-if="tab === 'disputes' && !loading">
      <t-empty
        v-if="
          !enabled ||
          !accepted ||
          !(
            canDispute ||
            (participant && state === states.disputed) ||
            (role === 'arbitrator' && state === states.disputed)
          )
        "
        size="small"
        :title="t('ui.noDispute')"
      />
      <t-form
        v-else-if="canDispute || (participant && state === states.disputed)"
        :disabled="busy"
        class="workspace-form"
        label-align="top"
        :data="evidence"
        @submit="publish('evidence', evidence, $event)"
      >
        <t-form-item :label="t('activity.evidence')" name="summary" :rules="requiredRule">
          <t-textarea
            v-model="evidence.summary"
            :autosize="{ minRows: 2, maxRows: 6 }"
            maxlength="4000"
          />
        </t-form-item>
        <t-form-item :label="t('terms.links')" name="links"
          ><t-textarea
            v-model="evidence.links"
            maxlength="2000"
            :autosize="{ minRows: 1, maxRows: 4 }"
        /></t-form-item>
        <t-button
          :loading="activeAction === 'evidence'"
          type="submit"
          variant="outline"
          :disabled="busy"
        >
          {{ t(canDispute ? 'work.openDispute' : 'work.submitEvidence') }}
        </t-button>
      </t-form>
      <t-form
        v-else
        :disabled="busy"
        class="workspace-form"
        label-align="top"
        :data="award"
        @submit="publish('ruling', award, $event)"
      >
        <t-form-item
          :label="t('work.freelancerShare', { amount: formatEther(milestone.balance) })"
          name="amount"
          :rules="requiredRule"
        >
          <t-input
            v-model="award.amount"
            maxlength="80"
            :input-props="{ inputmode: 'decimal' }"
            placeholder="0.01"
          />
        </t-form-item>
        <t-form-item :label="t('activity.ruling')" name="summary" :rules="requiredRule"
          ><t-textarea v-model="award.summary" maxlength="4000"
        /></t-form-item>
        <t-button :loading="activeAction === 'ruling'" type="submit" :disabled="busy">{{
          t('work.rule')
        }}</t-button>
      </t-form>
    </template>
    <ChangeOrders
      v-if="tab === 'changes' && !loading"
      :records="records"
      :project="project"
      :milestone="milestone"
      :role="role"
      :enabled="enabled && accepted && canChange"
      :busy="busy"
      :active-action="activeAction"
      @save-terms="emit('save-terms', $event, milestone)"
      @execute="(operation, options) => emit('execute', operation, options)"
    />
  </section>
</template>

<style scoped>
.milestone-tabs {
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
  padding-block: 16px 24px;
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
.explorer-link {
  margin-inline-start: auto;
}
.milestone-detail h3 {
  font-size: 16px;
  margin: 8px 0 12px;
}
.detail-grid {
  padding: 14px 16px;
  background: var(--td-bg-color-secondarycontainer);
  border-radius: var(--td-radius-medium);
}
.detail-grid .eth-amount {
  font-size: 20px;
  font-weight: 600;
  color: var(--td-brand-color);
}
.milestone-summary {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
}
.detail-grid dd {
  margin: 0 0 0.5rem;
}
.detail-grid dt {
  font-weight: 650;
}

.wallet-address {
  overflow-wrap: anywhere;
  font-family: monospace;
}
</style>
