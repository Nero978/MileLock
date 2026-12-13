<script setup>
import { formatEther } from 'ethers'
import { useI18n } from 'vue-i18n'
import { states } from '@/contracts/milelock.js'
import TermDetails from './TermDetails.vue'
import WalletAddress from '@/components/common/WalletAddress.vue'

const props = defineProps({
  project: { type: Object, required: true },
  records: { type: Object, required: true },
  milestone: { type: Object, required: true },
  role: { type: String, required: true },
  enabled: Boolean,
  busy: Boolean,
  activeAction: { type: String, default: null },
})
const emit = defineEmits(['execute', 'apply'])
const { t } = useI18n({ useScope: 'global' })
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
    <t-empty v-if="!milestone.proposals.length" size="small" :title="t('work.noChanges')" />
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
            :disabled="busy"
            @click="emit('apply', proposal, topUp(proposal))"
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
