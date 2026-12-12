<script setup>
import { ZeroHash, formatEther } from 'ethers'
import { Button, Card, Tag } from 'tdesign-vue-next'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import ChangeOrders from './ChangeOrders.vue'
import { states } from './contracts.js'
import { toAmount, toHash } from './inputs.js'

const props = defineProps({
  milestone: { type: Object, required: true },
  role: { type: String, required: true },
  accepted: Boolean,
  enabled: Boolean,
  busy: Boolean,
})
const emit = defineEmits(['execute'])
const { t, locale } = useI18n({ useScope: 'global' })
const delivery = ref('')
const evidence = ref('')
const award = ref('')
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
const due = computed(() => {
  const date = new Date(Number(props.milestone.dueAt) * 1000)
  return Number.isNaN(date.getTime())
    ? String(props.milestone.dueAt)
    : date.toLocaleString(locale.value)
})

function escrowAction(method, ...args) {
  emit('execute', ({ escrow }) => escrow[method](props.milestone.id, ...args))
}

function submitDelivery() {
  emit('execute', ({ escrow }) =>
    escrow.submit(props.milestone.id, props.milestone.version, toHash(delivery.value)),
  )
}

function submitEvidence(method) {
  emit('execute', ({ disputes }) => disputes[method](props.milestone.id, toHash(evidence.value)))
}

function decide() {
  emit('execute', ({ disputes }) =>
    disputes.rule(props.milestone.id, toAmount(award.value, 0n, props.milestone.balance)),
  )
}
</script>

<template>
  <Card :title="t('work.milestoneNumber', { id: String(milestone.id) })">
    <div class="milestone-summary">
      <Tag :theme="state === states.disputed ? 'danger' : 'primary'" variant="light">
        {{ t('work.states.' + state) }}
      </Tag>
      <span>{{ t('work.version', { version: String(milestone.version) }) }}</span>
    </div>
    <dl class="detail-grid">
      <dt>{{ t('work.amount') }}</dt>
      <dd>{{ formatEther(milestone.amount) }} ETH</dd>
      <dt>{{ t('work.held') }}</dt>
      <dd>{{ formatEther(milestone.balance) }} ETH</dd>
      <dt>{{ t('work.deadline') }}</dt>
      <dd>{{ due }}</dd>
      <dt>{{ t('work.scopeHash') }}</dt>
      <dd class="wallet-address">{{ milestone.scopeHash }}</dd>
      <template v-if="alreadyDelivered">
        <dt>{{ t('work.deliveryHash') }}</dt>
        <dd class="wallet-address">{{ milestone.deliveryHash }}</dd>
      </template>
    </dl>

    <template v-if="enabled && accepted">
      <div v-if="role === 'client' && state === states.open" class="workspace-actions">
        <Button
          :disabled="busy"
          @click="escrowAction('fund', milestone.version, { value: milestone.amount })"
        >
          {{ t('work.fund', { amount: formatEther(milestone.amount) }) }}
        </Button>
      </div>
      <form
        v-if="role === 'freelancer' && state === states.funded"
        class="workspace-form"
        @submit.prevent="submitDelivery"
      >
        <label>
          <span>{{ t('work.deliveryRef') }}</span>
          <textarea v-model="delivery" required maxlength="1000" rows="2" />
        </label>
        <p class="input-hint">{{ t('work.hashNote') }}</p>
        <Button type="submit" :disabled="busy">{{ t('work.submit') }}</Button>
      </form>
      <div v-if="role === 'client' && state === states.submitted" class="workspace-actions">
        <Button :disabled="busy" @click="escrowAction('approve', milestone.deliveryHash)">{{
          t('work.approve')
        }}</Button>
        <Button
          :disabled="busy"
          variant="outline"
          @click="escrowAction('requestRework', milestone.deliveryHash)"
          >{{ t('work.rework') }}</Button
        >
      </div>
      <form
        v-if="canDispute || (participant && state === states.disputed)"
        class="workspace-form"
        @submit.prevent="submitEvidence(canDispute ? 'openDispute' : 'submitEvidence')"
      >
        <label>
          <span>{{ t('work.evidenceRef') }}</span>
          <textarea v-model="evidence" required maxlength="1000" rows="2" />
        </label>
        <p class="input-hint">{{ t('work.hashNote') }}</p>
        <Button type="submit" variant="outline" :disabled="busy">
          {{ t(canDispute ? 'work.openDispute' : 'work.submitEvidence') }}
        </Button>
      </form>
      <form
        v-if="role === 'arbitrator' && state === states.disputed"
        class="workspace-form"
        @submit.prevent="decide"
      >
        <label>
          <span>{{ t('work.freelancerShare', { amount: formatEther(milestone.balance) }) }}</span>
          <input v-model="award" required inputmode="decimal" maxlength="80" placeholder="0.01" />
        </label>
        <Button type="submit" :disabled="busy">{{ t('work.rule') }}</Button>
      </form>
    </template>
  </Card>
  <ChangeOrders
    v-if="milestone.proposals.length || (enabled && accepted && canChange)"
    :milestone="milestone"
    :role="role"
    :enabled="enabled && accepted && canChange"
    :busy="busy"
    @execute="emit('execute', $event)"
  />
</template>
