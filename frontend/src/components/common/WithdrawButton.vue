<script setup>
import ExplorerLink from '@/components/common/ExplorerLink.vue'
import { dialogLock } from '@/composables/useSubmission.js'
import { ref, watch } from 'vue'
import { BrowserProvider, formatEther, isError } from 'ethers'
import { useI18n } from 'vue-i18n'
import { chainId, getContracts } from '@/contracts/milelock.js'
import { useDapp } from '@/composables/useDapp.js'
import { hasWithdrawal, waitForWithdrawal } from '@/utils/funds.js'

const props = defineProps({ credits: { type: BigInt, default: null } })
const emit = defineEmits(['confirmed'])
const { t } = useI18n()
const { wallet, account, deployment, walletIssue, walletMatchesSession } = useDapp()
const open = ref(false)
const busy = ref(false)
const hash = ref('')
const status = ref('')
let version = 0
watch([account, deployment, walletIssue, walletMatchesSession], () => {
  version++
  open.value = false
  hash.value = ''
  status.value = ''
})
watch(
  () => props.credits,
  () => {
    if (!busy.value) open.value = false
  },
)
async function withdraw() {
  if (
    !open.value ||
    busy.value ||
    !props.credits ||
    walletIssue.value ||
    !walletMatchesSession.value ||
    !deployment.value
  )
    return
  const id = version
  const amount = props.credits
  busy.value = true
  hash.value = ''
  status.value = 'work.tx.sign'
  try {
    const provider = new BrowserProvider(wallet, Number(chainId), { cacheTimeout: -1 })
    const signer = await provider.getSigner(account.value)
    if (id !== version) return
    if (amount !== props.credits) {
      status.value = ''
      return
    }
    const { escrow } = getContracts(deployment.value.contracts, signer)
    const sent = await escrow.withdraw()
    if (id !== version) return
    status.value = 'work.tx.pending'
    hash.value = sent.hash
    const receipt = await waitForWithdrawal(sent)
    if (id !== version) return
    hash.value = receipt.hash
    if (!hasWithdrawal(receipt, escrow, signer.address)) {
      status.value = 'work.errors.transaction'
      return
    }
    status.value = 'work.tx.confirmed'
    emit('confirmed')
  } catch (error) {
    if (id !== version) return
    status.value = isError(error, 'ACTION_REJECTED')
      ? 'work.tx.declined'
      : isError(error, 'TRANSACTION_REPLACED') && error.cancelled
        ? 'work.tx.cancelled'
        : 'work.errors.transaction'
  } finally {
    open.value = false
    busy.value = false
  }
}
</script>
<template>
  <div>
    <t-button :disabled="!credits || busy" @click="open = true">{{ t('funds.all') }}</t-button>
    <div v-if="status" role="status">
      {{ t(status) }}
      <ExplorerLink v-if="hash" :value="hash"></ExplorerLink>
    </div>
    <t-dialog
      v-bind="dialogLock(busy)"
      :visible="open"
      :header="t('funds.confirm')"
      :confirm-btn="{ content: t('work.withdraw'), loading: busy }"
      :cancel-btn="busy ? null : t('dashboard.cancel')"
      width="min(440px, 92vw)"
      @close="!busy && (open = false)"
      @confirm="withdraw"
    >
      <div class="feedback-stack">
        <t-alert v-if="busy && status" theme="info" :message="t(status)" />
        <strong class="numeric">{{ formatEther(credits ?? 0n) }} ETH</strong>
        <span>{{ t('funds.recipient') }} · Sepolia</span>
        <code style="overflow-wrap: anywhere">{{ account }}</code>
        <span>{{ t('funds.notice') }}</span>
      </div>
    </t-dialog>
  </div>
</template>
