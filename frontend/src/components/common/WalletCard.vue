<script setup>
import DataSkeleton from './DataSkeleton.vue'
import { useI18n } from 'vue-i18n'
import { useDapp } from '../../composables/useDapp.js'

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
  <t-card :title="title ?? t('wallet.title')">
    <DataSkeleton v-if="!walletReady" /><template v-else-if="account">
      <p class="wallet-address">{{ account }}</p>
      <div v-if="onSepolia">
        <p>{{ t('wallet.connected') }}</p>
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
.wallet-address {
  overflow-wrap: anywhere;
  font-family: monospace;
}
</style>
