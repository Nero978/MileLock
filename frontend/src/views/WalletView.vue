<script setup>
import { useI18n } from 'vue-i18n'
import WalletCard from '../components/common/WalletCard.vue'
const { t } = useI18n({ useScope: 'global' })
</script>
<template>
  <section class="intro">
    <p class="eyebrow">ETHEREUM SEPOLIA</p>
    <h1>{{ t('wallet.title') }}</h1>
    <p>{{ t('login.note') }}</p>
  </section>
  <div class="wallet-page"><WalletCard /></div>
</template>

<style scoped>
.wallet-page {
  max-width: 40rem;
}
</style>
