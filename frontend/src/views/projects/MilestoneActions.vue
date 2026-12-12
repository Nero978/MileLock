<script setup>
import { ZeroHash, formatEther } from 'ethers'
import { Button, Card, Form, FormItem, Input, Tag, Textarea } from 'tdesign-vue-next'
import { computed, reactive } from 'vue'
import { useI18n } from 'vue-i18n'
import { formatUnixSeconds } from '../../utils/dateTime.js'
import ChangeOrders from './ChangeOrders.vue'
import { states } from '../../contracts/milelock.js'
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
const due = computed(() => formatUnixSeconds(props.milestone.dueAt, locale.value))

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
      <Form
        v-if="role === 'freelancer' && state === states.funded"
        class="workspace-form"
        :data="delivery"
        @submit="submitDelivery"
      >
        <FormItem :label="t('work.deliveryRef')" name="reference" :rules="requiredRule">
          <Textarea
            v-model="delivery.reference"
            :autosize="{ minRows: 2, maxRows: 4 }"
            maxlength="1000"
          />
        </FormItem>
        <p class="input-hint">{{ t('work.hashNote') }}</p>
        <Button type="submit" :disabled="busy">{{ t('work.submit') }}</Button>
      </Form>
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
      <Form
        v-if="canDispute || (participant && state === states.disputed)"
        class="workspace-form"
        :data="evidence"
        @submit="submitEvidence(canDispute ? 'openDispute' : 'submitEvidence', $event)"
      >
        <FormItem :label="t('work.evidenceRef')" name="reference" :rules="requiredRule">
          <Textarea
            v-model="evidence.reference"
            :autosize="{ minRows: 2, maxRows: 4 }"
            maxlength="1000"
          />
        </FormItem>
        <p class="input-hint">{{ t('work.hashNote') }}</p>
        <Button type="submit" variant="outline" :disabled="busy">
          {{ t(canDispute ? 'work.openDispute' : 'work.submitEvidence') }}
        </Button>
      </Form>
      <Form
        v-if="role === 'arbitrator' && state === states.disputed"
        class="workspace-form"
        :data="award"
        @submit="decide"
      >
        <FormItem
          :label="t('work.freelancerShare', { amount: formatEther(milestone.balance) })"
          name="amount"
          :rules="requiredRule"
        >
          <Input
            v-model="award.amount"
            maxlength="80"
            :input-props="{ inputmode: 'decimal' }"
            placeholder="0.01"
          />
        </FormItem>
        <Button type="submit" :disabled="busy">{{ t('work.rule') }}</Button>
      </Form>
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

<style scoped>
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
