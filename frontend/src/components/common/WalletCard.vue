<script setup>
import WalletAddress from './WalletAddress.vue'
import { useI18n } from 'vue-i18n'
import { useDapp } from '@/composables/useDapp.js'

defineProps({
  title: {
    type: String,
    default: null,
  },
})

const { t } = useI18n({ useScope: 'global' })
const {
  walletReady,
  account,
  onSepolia,
  connecting,
  switching,
  connectWallet,
  switchToSepolia,
  walletMatchesSession,
  signingIn,
  signIn,
  signOut,
} = useDapp()
</script>

<template>
  <t-card
    body-class-name="feedback-stack"
    :body-style="{ justifyItems: 'start', minHeight: '5rem' }"
    :title="title ?? t('wallet.title')"
  >
    <t-skeleton
      v-if="!walletReady"
      style="width: 100%"
      theme="text"
      animation="gradient"
      role="status"
      :aria-label="t('ui.loading')"
    />
    <template v-else-if="account">
      <WalletAddress :address="account" />
      <div v-if="onSepolia" class="feedback-stack">
        <p class="connected">{{ t('wallet.connected') }}</p>
        <t-button v-if="walletMatchesSession" variant="outline" @click="signOut">
          {{ t('work.auth.signOut') }}
        </t-button>
        <t-button v-else :loading="signingIn" @click="signIn">
          {{ t('work.auth.signIn') }}
        </t-button>
      </div>
      <t-button v-else :loading="switching" @click="switchToSepolia">
        {{ t('wallet.switchToSepolia') }}
      </t-button>
    </template>
    <t-button v-else :loading="connecting" @click="connectWallet">{{
      t('wallet.connect')
    }}</t-button>
  </t-card>
</template>
<style scoped>
.connected {
  margin: 0;
}
</style>
