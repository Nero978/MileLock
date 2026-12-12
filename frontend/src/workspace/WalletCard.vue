<script setup>
import { Button, Card } from 'tdesign-vue-next'
import { useI18n } from 'vue-i18n'
import { useDapp } from './useDapp.js'

const { t } = useI18n({ useScope: 'global' })
const {
  account,
  onSepolia,
  walletMessage,
  connecting,
  switching,
  connectWallet,
  switchToSepolia,
  authenticated,
  signingIn,
  signIn,
  signOut,
} = useDapp()
</script>

<template>
  <Card :title="t('wallet.title')">
    <template v-if="account">
      <p class="wallet-address">{{ account }}</p>
      <div v-if="onSepolia">
        <p>{{ t('wallet.connected') }}</p>
        <Button v-if="authenticated" variant="outline" @click="signOut">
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
    <p v-if="walletMessage" role="status">{{ t(walletMessage) }}</p>
  </Card>
</template>
