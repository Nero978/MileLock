<script setup>
import { formatEther } from 'ethers'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { dateFromUnixSeconds, formatUnixSeconds } from '../../utils/dateTime.js'
import { states } from '../../contracts/milelock.js'
import { milestoneTerms } from './inputs.js'
import TermsFields from './TermsFields.vue'

const props = defineProps({
  milestone: { type: Object, required: true },
  role: { type: String, required: true },
  enabled: Boolean,
  busy: Boolean,
})
const emit = defineEmits(['execute'])
const { t, locale } = useI18n({ useScope: 'global' })
const showForm = ref(false)
const terms = ref({ amount: '', dueAt: '', scope: '' })

function proposalForm() {
  if (!showForm.value) {
    terms.value = {
      amount: formatEther(props.milestone.amount),
      dueAt: dateFromUnixSeconds(props.milestone.dueAt),
      scope: '',
    }
  }
  showForm.value = !showForm.value
}

function propose({ validateResult }) {
  if (validateResult !== true) return
  emit('execute', ({ changes }) =>
    changes.propose(props.milestone.id, ...milestoneTerms(terms.value, props.milestone.amount)),
  )
}

function current(proposal) {
  return (
    !proposal.applied &&
    proposal.baseVersion === props.milestone.version &&
    proposal.dueAt > BigInt(Math.floor(Date.now() / 1000))
  )
}

function changeStatus(proposal) {
  if (proposal.applied) return 'work.applied'
  if (!current(proposal)) return 'work.expired'
  if (proposal.clientApproved && proposal.freelancerApproved) return 'work.bothApproved'
  return 'work.awaitingApprovals'
}

function ownApproval(proposal) {
  return props.role === 'client' ? proposal.clientApproved : proposal.freelancerApproved
}

function topUp(proposal) {
  return Number(props.milestone.state) === states.funded
    ? proposal.amount - props.milestone.balance
    : 0n
}
</script>

<template>
  <t-card :title="t('work.changeOrders')">
    <p class="input-hint">{{ t('ui.changesScope') }}</p>
    <template v-if="enabled">
      <t-button variant="outline" :aria-expanded="showForm" @click="proposalForm">
        {{ t(showForm ? 'work.close' : 'work.propose') }}
      </t-button>
      <t-form
        v-if="showForm"
        class="workspace-form"
        label-align="top"
        :data="terms"
        @submit="propose"
      >
        <TermsFields v-model="terms" />
        <p class="input-hint">{{ t('work.hashNote') }}</p>
        <t-button type="submit" :disabled="busy">{{ t('work.propose') }}</t-button>
      </t-form>
    </template>
    <p v-if="!milestone.proposals.length">{{ t('work.noChanges') }}</p>
    <ul v-else class="proposal-list">
      <li v-for="proposal in milestone.proposals" :key="String(proposal.id)">
        <strong class="numeric">{{ t('work.proposalNumber', { id: String(proposal.id) }) }}</strong>
        <p class="numeric">
          {{ t(changeStatus(proposal)) }} · {{ formatEther(proposal.amount) }} ETH ·
          {{ formatUnixSeconds(proposal.dueAt, locale) }}
        </p>
        <p class="wallet-address">{{ proposal.scopeHash }}</p>
        <p class="input-hint">
          {{ t('work.roles.client') }}
          {{ t(proposal.clientApproved ? 'work.approved' : 'work.waiting') }}
          ·
          {{ t('work.roles.freelancer') }}
          {{ t(proposal.freelancerApproved ? 'work.approved' : 'work.waiting') }}
        </p>
        <div v-if="enabled && current(proposal)" class="workspace-actions">
          <t-button
            variant="outline"
            :disabled="busy"
            @click="
              emit('execute', ({ changes }) =>
                changes.setApproval(proposal.id, !ownApproval(proposal)),
              )
            "
          >
            {{ t(ownApproval(proposal) ? 'work.revoke' : 'work.confirmChange') }}
          </t-button>
          <t-button
            v-if="role === 'client' && proposal.clientApproved && proposal.freelancerApproved"
            :disabled="busy"
            @click="
              emit('execute', ({ changes }) =>
                changes.applyChange(proposal.id, { value: topUp(proposal) }),
              )
            "
          >
            {{
              topUp(proposal) > 0n
                ? t('work.applyWithTopUp', { amount: formatEther(topUp(proposal)) })
                : t('work.applyChange')
            }}
          </t-button>
        </div>
      </li>
    </ul>
  </t-card>
</template>

<style scoped>
.proposal-list {
  list-style: none;
  padding: 0;
  margin-bottom: 0;
}
.proposal-list li {
  border-top: 1px solid var(--td-component-border);
  padding-block: 0.65rem;
}

.wallet-address {
  overflow-wrap: anywhere;
  font-family: monospace;
}
</style>
