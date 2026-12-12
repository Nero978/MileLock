<script setup>
import { Button, Card } from 'tdesign-vue-next'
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
  <Card :title="title ?? t('wallet.title')">
    <template v-if="account">
      <p class="wallet-address">{{ account }}</p>
      <div v-if="onSepolia">
        <p>{{ t('wallet.connected') }}</p>
        <Button v-if="walletMatchesSession" variant="outline" @click="signOut">
          {{ t('work.auth.signOut') }}
        </Button>
        <Button v-else :loading="signingIn" @click="signIn">
          {{ t('work.auth.signIn') }}
        </Button>
      </div>
      <Button v-else :loading="switching" @click="switchToSepolia">
        {{ t('wallet.switchToSepolia') }}
      </Button>
    </template>
    <Button v-else :loading="connecting" @click="connectWallet">{{ t('wallet.connect') }}</Button>
  </Card>
</template>

<style scoped>
.wallet-address {
  overflow-wrap: anywhere;
  font-family: monospace;
}
</style>
