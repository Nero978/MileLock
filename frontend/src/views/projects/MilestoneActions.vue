<script setup>
import { ZeroHash, formatEther } from 'ethers'
import { computed, reactive, shallowRef, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import ChangeOrders from './ChangeOrders.vue'
import { listTerms } from '@/api/content.js'
import { resolveTerms } from '@/utils/terms.js'
import { useDapp } from '@/composables/useDapp.js'
import TermDetails from './TermDetails.vue'
import { chainId, states } from '@/contracts/milelock.js'
import { toAmount, toHash } from '@/utils/inputs.js'

const props = defineProps({
  tab: { type: String, required: true },
  project: { type: Object, required: true },
  milestone: { type: Object, required: true },
  role: { type: String, required: true },
  accepted: Boolean,
  enabled: Boolean,
  busy: Boolean,
})
const emit = defineEmits(['execute', 'save-terms'])
const { t } = useI18n({ useScope: 'global' })
const { deployment, account } = useDapp()
const originals = shallowRef([])
const loading = ref(false)
const failed = ref(false)
const records = computed(() => resolveTerms(props.milestone, originals.value))
watch(
  [() => props.milestone, () => props.enabled, () => props.role, account, deployment],
  async ([milestone, enabled, role], _, onCleanup) => {
    let stale = false
    onCleanup(() => {
      stale = true
    })
    originals.value = []
    failed.value = false
    loading.value = false
    if (!enabled || role === 'viewer' || !deployment.value) return
    loading.value = true
    try {
      const rows = await listTerms({
        chain_id: Number(chainId),
        registry: deployment.value.contracts.ProjectRegistry,
        project_id: String(milestone.projectId),
        milestone_id: String(milestone.id),
      })
      if (!stale) originals.value = rows
    } catch {
      if (!stale) failed.value = true
    } finally {
      if (!stale) loading.value = false
    }
  },
  { immediate: true },
)
const delivery = reactive({ reference: '' })
const evidence = reactive({ reference: '' })
const award = reactive({ amount: '' })
const requiredRule = computed(() => [{ required: true, message: t('form.required') }])
const state = computed(() => Number(props.milestone.state))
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
  emit('execute', ({ escrow }) => escrow[method](props.milestone.id, ...args))
}

function submitDelivery({ validateResult }) {
  if (validateResult !== true) return
  emit('execute', ({ escrow }) =>
    escrow.submit(props.milestone.id, props.milestone.version, toHash(delivery.reference)),
  )
}

function submitEvidence(method, { validateResult }) {
  if (validateResult !== true) return
  emit('execute', ({ disputes }) =>
    disputes[method](props.milestone.id, toHash(evidence.reference)),
  )
}

function decide({ validateResult }) {
  if (validateResult !== true) return
  emit('execute', ({ disputes }) =>
    disputes.rule(props.milestone.id, toAmount(award.amount, 0n, props.milestone.balance)),
  )
}
</script>

<template>
  <t-card class="numeric-title" :title="t('work.milestoneNumber', { id: String(milestone.id) })">
    <div class="milestone-summary">
      <t-tag
        :theme="
          state === states.disputed ? 'danger' : state === states.settled ? 'success' : 'primary'
        "
        variant="light"
        >{{ t('work.states.' + state) }}</t-tag
      >
      <span class="numeric">{{ t('work.version', { version: String(milestone.version) }) }}</span>
    </div>
    <t-skeleton v-if="loading" theme="paragraph" animation="gradient" />
    <t-alert v-else-if="failed" theme="warning" :message="t('terms.unavailable')" />
    <template v-if="tab === 'milestones'">
      <t-steps
        v-if="state !== states.disputed"
        :current="[0, 1, 2, 4].indexOf(state)"
        readonly
        layout="horizontal"
        size="small"
        class="progress"
      >
        <t-step-item v-for="step in [0, 1, 2, 4]" :key="step" :title="t('work.states.' + step)" />
      </t-steps>
      <template v-if="!loading">
        <h3>{{ t('terms.current') }}</h3>
        <TermDetails :record="records.current" :name="records.name" />
        <t-collapse v-if="milestone.version > 1n">
          <t-collapse-panel :header="t('terms.history')" value="history">
            <t-paragraph v-if="BigInt(records.history.length) < milestone.version - 1n">{{
              t('terms.partial')
            }}</t-paragraph>
            <div v-for="record in records.history" :key="String(record.version)">
              <h4>{{ t('work.version', { version: String(record.version) }) }}</h4>
              <TermDetails
                :record="record"
                :name="records.name"
              /></div></t-collapse-panel></t-collapse
      ></template>
      <dl class="detail-grid">
        <dt>{{ t('work.held') }}</dt>
        <dd class="numeric eth-amount">{{ formatEther(milestone.balance) }} ETH</dd>
        <template v-if="alreadyDelivered">
          <dt>{{ t('work.deliveryHash') }}</dt>
          <dd class="wallet-address">{{ milestone.deliveryHash }}</dd>
        </template>
      </dl></template
    >

    <template v-if="tab === 'milestones' && enabled && accepted">
      <div v-if="role === 'client' && state === states.open" class="workspace-actions">
        <t-button
          :disabled="busy"
          @click="escrowAction('fund', milestone.version, { value: milestone.amount })"
        >
          {{ t('work.fund', { amount: formatEther(milestone.amount) }) }}
        </t-button>
      </div>
      <t-form
        v-if="role === 'freelancer' && state === states.funded"
        class="workspace-form"
        label-align="top"
        :data="delivery"
        @submit="submitDelivery"
      >
        <t-form-item :label="t('work.deliveryRef')" name="reference" :rules="requiredRule">
          <t-textarea
            v-model="delivery.reference"
            :autosize="{ minRows: 2, maxRows: 4 }"
            maxlength="1000"
          />
        </t-form-item>
        <p class="input-hint">{{ t('work.hashNote') }}</p>
        <t-button type="submit" :disabled="busy">{{ t('work.submit') }}</t-button>
      </t-form>
      <div v-if="role === 'client' && state === states.submitted" class="workspace-actions">
        <t-button :disabled="busy" @click="escrowAction('approve', milestone.deliveryHash)">{{
          t('work.approve')
        }}</t-button>
        <t-button
          :disabled="busy"
          variant="outline"
          @click="escrowAction('requestRework', milestone.deliveryHash)"
          >{{ t('work.rework') }}</t-button
        >
      </div>
    </template>
    <template v-if="tab === 'disputes'">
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
        class="workspace-form"
        label-align="top"
        :data="evidence"
        @submit="submitEvidence(canDispute ? 'openDispute' : 'submitEvidence', $event)"
      >
        <t-form-item :label="t('work.evidenceRef')" name="reference" :rules="requiredRule">
          <t-textarea
            v-model="evidence.reference"
            :autosize="{ minRows: 2, maxRows: 4 }"
            maxlength="1000"
          />
        </t-form-item>
        <p class="input-hint">{{ t('work.hashNote') }}</p>
        <t-button type="submit" variant="outline" :disabled="busy">
          {{ t(canDispute ? 'work.openDispute' : 'work.submitEvidence') }}
        </t-button>
      </t-form>
      <t-form v-else class="workspace-form" label-align="top" :data="award" @submit="decide">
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
        <t-button type="submit" :disabled="busy">{{ t('work.rule') }}</t-button>
      </t-form>
    </template>
  </t-card>
  <ChangeOrders
    v-if="tab === 'changes' && !loading"
    :records="records"
    :project="project"
    :milestone="milestone"
    :role="role"
    :enabled="enabled && accepted && canChange"
    :busy="busy"
    @save-terms="emit('save-terms', $event, milestone)"
    @execute="emit('execute', $event)"
  />
</template>

<style scoped>
.progress {
  margin-top: 16px;
  overflow: auto;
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
