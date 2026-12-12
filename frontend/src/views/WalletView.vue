<script setup>
import { useI18n } from 'vue-i18n'
import WalletCard from '../components/common/WalletCard.vue'
const { t } = useI18n({ useScope: 'global' })
</script>
<template>
  <section class="intro">
    <t-title level="h1">{{ t('wallet.title') }}</t-title>
    <t-paragraph>{{ t('login.note') }}</t-paragraph>
  </section>
  <div class="wallet-page"><WalletCard /></div>
</template>

<style scoped>
.wallet-page {
  max-width: 40rem;
}

.intro {
  margin-block: 2.5rem 2rem;
}
</style>
