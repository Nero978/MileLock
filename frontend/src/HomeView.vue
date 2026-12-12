<script setup>
import { Button, Card } from 'tdesign-vue-next'
import { onMounted, onUnmounted, ref } from 'vue'

const account = ref('')
const walletMessage = ref('')
const connecting = ref(false)
const wallet = window.ethereum

function updateAccount(accounts) {
  account.value = accounts[0] ?? ''
}

onMounted(async () => {
  if (!wallet) return
  wallet.on?.('accountsChanged', updateAccount)
  try {
    updateAccount(await wallet.request({ method: 'eth_accounts' }))
  } catch {
    walletMessage.value = 'Wallet access requires a connection.'
  }
})

onUnmounted(() => wallet?.removeListener?.('accountsChanged', updateAccount))

async function connectWallet() {
  walletMessage.value = ''
  if (!wallet) {
    walletMessage.value = 'Install MetaMask or another Ethereum browser wallet to connect.'
    return
  }
  connecting.value = true
  try {
    updateAccount(await wallet.request({ method: 'eth_requestAccounts' }))
  } catch (error) {
    walletMessage.value =
      error?.code === 4001 ? 'Wallet connection declined.' : 'Could not connect to the wallet.'
  } finally {
    connecting.value = false
  }
}
</script>

<template>
  <section class="intro">
    <h1>Milestone escrow</h1>
    <p>Manage freelance milestones, change orders, and payment disputes.</p>
  </section>
  <Card title="Wallet">
    <p v-if="account" class="wallet-address">{{ account }}</p>
    <Button v-else :loading="connecting" @click="connectWallet">Connect wallet</Button>
    <p v-if="walletMessage" role="status">{{ walletMessage }}</p>
  </Card>
</template>
