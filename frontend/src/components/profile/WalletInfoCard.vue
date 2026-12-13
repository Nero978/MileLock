<script setup>
import { formatEther, BrowserProvider } from 'ethers'
import { ref, watch, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { chainId, getContracts } from '@/contracts/milelock.js'
import { useDapp } from '@/composables/useDapp.js'
import WalletCard from '@/components/common/WalletCard.vue'
import WalletAddress from '@/components/common/WalletAddress.vue'
const { t } = useI18n()
const {
  account,
  wallet,
  walletReady,
  onSepolia,
  walletMatchesSession,
  deployment,
  loadingDeployment,
} = useDapp()
const ready = computed(() => walletMatchesSession.value && onSepolia.value)
const balances = ref(null)
const loading = ref(false)
const retry = ref(0)
watch(
  [ready, account, deployment, loadingDeployment, retry],
  async ([connected, address, manifest, pending], _, onCleanup) => {
    let stale = false
    onCleanup(() => {
      stale = true
    })
    balances.value = null
    loading.value = false
    if (!connected || pending) return
    loading.value = true
    try {
      const provider = new BrowserProvider(wallet, Number(chainId), { cacheTimeout: -1 })
      const blockTag = await provider.getBlockNumber()
      const values = await Promise.all([
        provider.getBalance(address, blockTag),
        manifest
          ? getContracts(manifest.contracts, provider).escrow.withdrawable(address, { blockTag })
          : null,
      ])
      if (!stale) balances.value = values
    } catch {
      if (!stale) balances.value = null
    } finally {
      if (!stale) loading.value = false
    }
  },
  { immediate: true },
)
</script>
<template>
  <t-card v-if="!walletReady" :title="t('wallet.title')"
    ><t-skeleton theme="paragraph" animation="gradient" role="status" :aria-label="t('ui.loading')"
  /></t-card>

  <WalletCard v-else-if="!ready" :title="t('wallet.recovery.title')" />
  <t-card v-else body-class-name="feedback-stack" :title="t('wallet.title')">
    <template #actions
      ><t-button size="small" variant="outline" :loading="loading" @click="retry++">{{
        t('status.retry')
      }}</t-button></template
    >
    <t-descriptions :column="1">
      <t-descriptions-item :label="t('ui.address')"
        ><WalletAddress :address="account"
      /></t-descriptions-item>
      <t-descriptions-item :label="t('ui.network')"
        ><t-tag theme="success">Ethereum Sepolia</t-tag></t-descriptions-item
      >
    </t-descriptions>
    <t-divider style="margin: 0" />
    <t-skeleton
      v-if="loading || loadingDeployment"
      theme="paragraph"
      animation="gradient"
      role="status"
      :aria-label="t('ui.loading')"
    />

    <t-row v-else-if="balances" :gutter="[16, 16]"
      ><t-col
        v-for="(label, i) in ['ui.walletBalance', 'dashboard.balance']"
        :key="label"
        :span="12"
        :sm="6"
      >
        <t-paragraph>{{ t(label) }}</t-paragraph>
        <strong v-if="balances[i] !== null" class="numeric eth-amount"
          >{{ formatEther(balances[i]) }} ETH</strong
        ><t-alert v-else theme="warning" :message="t('work.noDeployment')" /> </t-col
    ></t-row>
    <t-alert v-else theme="error" :message="t('work.errors.read')" />
  </t-card>
</template>
<style scoped>
strong {
  font-size: 24px;
}
</style>
