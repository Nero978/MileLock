<script setup>
import { Paragraph, Text, Title } from 'tdesign-vue-next'
import { useI18n } from 'vue-i18n'
import WalletCard from '../components/common/WalletCard.vue'
const { t } = useI18n({ useScope: 'global' })
</script>
<template>
  <section class="intro">
    <p class="eyebrow"><Text strong theme="secondary">ETHEREUM SEPOLIA</Text></p>
    <Title level="h1">{{ t('wallet.title') }}</Title>
    <Paragraph>{{ t('login.note') }}</Paragraph>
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
