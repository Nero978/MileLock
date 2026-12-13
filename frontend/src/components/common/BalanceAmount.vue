<script setup>
import { formatEther } from 'ethers'
import { useI18n } from 'vue-i18n'

defineProps({
  amount: { type: [BigInt, String], default: null },
  loading: Boolean,
})
const { t } = useI18n()
</script>

<template>
  <div class="balance-amount numeric">
    <t-skeleton
      v-if="loading && amount === null"
      :row-col="[[{ width: '100%', height: 'min(1.5rem, 1.2em)' }]]"
      animation="gradient"
      role="status"
      :aria-label="t('ui.loading')"
    />
    <span v-else-if="amount !== null">{{ formatEther(amount) }} ETH</span>
    <span v-else>—</span>
  </div>
</template>

<style scoped>
.balance-amount {
  display: flex;
  align-items: center;
  min-height: 1lh;
  line-height: 1.3;
  overflow-wrap: anywhere;
}
.balance-amount :deep(.t-skeleton) {
  width: min(9rem, 100%);
}
</style>
