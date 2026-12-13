<script setup>
import { formatEther } from 'ethers'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { dateFromUnixSeconds } from '@/utils/dateTime.js'
import { states } from '@/contracts/milelock.js'
import { emptyTerms } from '@/utils/terms.js'
import TermDetails from './TermDetails.vue'
import WalletAddress from '@/components/common/WalletAddress.vue'
import TermsFields from './TermsFields.vue'

const props = defineProps({
  project: { type: Object, required: true },
  records: { type: Object, required: true },
  milestone: { type: Object, required: true },
  role: { type: String, required: true },
  enabled: Boolean,
  busy: Boolean,
  activeAction: { type: String, default: null },
})
const emit = defineEmits(['execute', 'save-terms'])
const { t } = useI18n({ useScope: 'global' })
const showForm = ref(false)
const terms = ref(emptyTerms())

function proposalForm() {
  if (!showForm.value) {
    terms.value = {
      ...emptyTerms(),
      amount: formatEther(props.milestone.amount),
      dueAt: dateFromUnixSeconds(props.milestone.dueAt),
      ...props.records.current.fields,
      reason: '',
    }
  }
  showForm.value = !showForm.value
}

function propose({ validateResult }) {
  if (props.busy || validateResult !== true) return
  emit('save-terms', terms.value)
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
  <section :aria-label="t('work.changeOrders')">
    <template v-if="enabled">
      <t-button
        variant="text"
        theme="primary"
        :disabled="busy"
        :aria-expanded="showForm"
        @click="proposalForm"
      >
        <template #icon><CloseIcon v-if="showForm" /><AddIcon v-else /></template>
        {{ t(showForm ? 'work.close' : 'work.propose') }}
      </t-button>
      <t-form
        v-if="showForm"
        :disabled="busy"
        class="workspace-form"
        label-align="top"
        :data="terms"
        @submit="propose"
      >
        <TermsFields v-model="terms" change />

        <t-button :loading="activeAction === 'change_order'" type="submit" :disabled="busy">{{
          t('work.propose')
        }}</t-button>
      </t-form>
    </template>
    <t-empty
      v-if="!milestone.proposals.length && !showForm"
      size="small"
      :title="t('work.noChanges')"
    />
    <ul v-if="milestone.proposals.length" class="proposal-list">
      <li v-for="proposal in milestone.proposals" :key="String(proposal.id)">
        <strong class="numeric">{{ t('work.proposalNumber', { id: String(proposal.id) }) }}</strong>

        <t-tag :theme="proposal.applied ? 'success' : 'default'">{{
          t(changeStatus(proposal))
        }}</t-tag>
        <t-row :gutter="20">
          <t-col :span="12" :md="6"
            ><h4>
              {{ t('terms.before') }} ·
              {{ t('work.version', { version: String(proposal.baseVersion) }) }}
            </h4>
            <TermDetails :record="records.versions.get(proposal.baseVersion)" :name="records.name"
          /></t-col>
          <t-col :span="12" :md="6"
            ><h4>
              {{ t('terms.after')
              }}<template v-if="proposal.applied">
                · {{ t('work.version', { version: String(proposal.baseVersion + 1n) }) }}</template
              >
            </h4>
            <TermDetails :record="records.proposals.get(proposal.id)" :name="records.name"
          /></t-col>
        </t-row>
        <p v-for="party in ['client', 'freelancer']" :key="party">
          {{ t('work.roles.' + party) }} <WalletAddress :address="project[party]" /> ·
          {{ t(proposal[party + 'Approved'] ? 'work.approved' : 'work.waiting') }}
        </p>
        <p v-if="current(proposal)" class="numeric">
          {{ t('terms.topUp') }} · {{ formatEther(topUp(proposal)) }} ETH
        </p>
        <div v-if="enabled && current(proposal)" class="workspace-actions">
          <t-button
            :loading="activeAction === 'approve:' + proposal.id"
            variant="outline"
            :disabled="busy"
            @click="
              emit(
                'execute',
                ({ changes }) => changes.setApproval(proposal.id, !ownApproval(proposal)),
                { action: 'approve:' + proposal.id },
              )
            "
          >
            {{ t(ownApproval(proposal) ? 'work.revoke' : 'work.confirmChange') }}
          </t-button>
          <t-button
            v-if="role === 'client' && proposal.clientApproved && proposal.freelancerApproved"
            :loading="activeAction === 'apply:' + proposal.id"
            :disabled="busy"
            @click="
              emit(
                'execute',
                ({ changes }) => changes.applyChange(proposal.id, { value: topUp(proposal) }),
                { action: 'apply:' + proposal.id },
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
  </section>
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
</style>
