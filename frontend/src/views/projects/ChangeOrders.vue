<script setup>
import RecordSteps from './RecordSteps.vue'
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

function changeEvent(proposal) {
  if (proposal.applied) return 'Applied'
  return current(proposal) ? 'Proposed' : 'Expired'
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
    <RecordSteps
      v-else
      v-slot="{ record: proposal, theme }"
      :records="milestone.proposals"
      :event-kind="changeEvent"
      row-key="id"
    >
      <article>
        <header>
          <strong class="numeric">{{
            t('work.proposalNumber', { id: String(proposal.id) })
          }}</strong>
          <t-tag variant="light" :theme="theme">{{ t(changeStatus(proposal)) }}</t-tag>
        </header>
        <div class="comparison">
          <section>
            <h4 class="numeric">
              {{ t('terms.before') }} ·
              {{ t('work.version', { version: String(proposal.baseVersion) }) }}
            </h4>
            <TermDetails :record="records.versions.get(proposal.baseVersion)" />
          </section>
          <section>
            <h4 class="numeric">
              {{ t('terms.after')
              }}<template v-if="proposal.applied">
                · {{ t('work.version', { version: String(proposal.baseVersion + 1n) }) }}</template
              >
            </h4>
            <TermDetails :record="records.proposals.get(proposal.id)" />
          </section>
        </div>
        <div class="parties">
          <div v-for="party in ['client', 'freelancer']" :key="party" class="party">
            <span>{{ t('work.roles.' + party) }}</span><WalletAddress :address="project[party]" />
            <t-tag variant="light" :theme="proposal[party + 'Approved'] ? 'success' : 'default'">{{
              t(proposal[party + 'Approved'] ? 'work.approved' : 'work.waiting')
            }}</t-tag>
          </div>
        </div>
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
            <span class="numeric eth-amount">{{
              topUp(proposal) > 0n
                ? t('work.applyWithTopUp', { amount: formatEther(topUp(proposal)) })
                : t('work.applyChange')
            }}</span>
          </t-button>
        </div>
      </article>
    </RecordSteps>
  </section>
</template>

<style scoped>
article {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 16px;
}
header {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px 12px;
}
header strong {
  font-size: 16px;
}
.comparison {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 265px), 1fr));
  gap: 12px;
}
.comparison section {
  min-width: 0;
  padding: 14px;
  border-radius: var(--td-radius-medium);
  border: 1px solid var(--td-component-border);
}
h4 {
  margin: 0 0 12px;
  font-size: 14px;
}
.parties {
  display: grid;
  grid-template-columns: max-content minmax(0, 1fr) max-content;
  max-width: 360px;
  gap: 8px 12px;
  align-items: center;
  justify-items: start;
}
.party {
  display: contents;
}
@media (max-width: 400px) {
  .parties {
    grid-template-columns: minmax(0, 1fr);
    justify-items: stretch;
    gap: 12px;
  }
  .party {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: center;
    gap: 4px 10px;
  }
  .party > :last-child {
    grid-column: 2;
    grid-row: 1 / span 2;
  }
}

.party > span:first-child {
  min-width: 4em;
  color: var(--td-text-color-secondary);
}
p {
  margin: 0;
}
</style>
