<script setup>
import { Button, Card } from 'tdesign-vue-next'
import { onMounted, onUnmounted, ref } from 'vue'

const sepoliaChainId = '0xaa36a7'
const contractNames = [
  'ProjectRegistry',
  'MilestoneEscrow',
  'ChangeOrderManager',
  'DisputeResolution',
]
const account = ref('')
const chainId = ref('')
const walletMessage = ref('')
const connecting = ref(false)
const switching = ref(false)
const deployment = ref(null)
const loadingDeployment = ref(true)
const wallet = window.ethereum

function updateAccount(accounts) {
  account.value = accounts[0] ?? ''
}

function updateChain(chain) {
  chainId.value = chain.toLowerCase()
}

async function loadDeployment() {
  try {
    const response = await fetch('/deployment.json', { cache: 'no-store' })
    if (!response.ok) return
    const manifest = await response.json()
    if (
      manifest.chainId === 11155111 &&
      contractNames.every((name) => /^0x[0-9a-f]{40}$/i.test(manifest.contracts?.[name]))
    ) {
      deployment.value = manifest
    }
  } catch {
    deployment.value = null
  } finally {
    loadingDeployment.value = false
  }
}

onMounted(async () => {
  void loadDeployment()
  if (!wallet) return
  wallet.on?.('accountsChanged', updateAccount)
  wallet.on?.('chainChanged', updateChain)
  try {
    const [accounts, chain] = await Promise.all([
      wallet.request({ method: 'eth_accounts' }),
      wallet.request({ method: 'eth_chainId' }),
    ])
    updateAccount(accounts)
    updateChain(chain)
  } catch {
    walletMessage.value = 'Wallet access requires a connection.'
  }
})

onUnmounted(() => {
  wallet?.removeListener?.('accountsChanged', updateAccount)
  wallet?.removeListener?.('chainChanged', updateChain)
})

async function connectWallet() {
  walletMessage.value = ''
  if (!wallet) {
    walletMessage.value = 'Install MetaMask or another Ethereum browser wallet to connect.'
    return
  }
  connecting.value = true
  try {
    updateAccount(await wallet.request({ method: 'eth_requestAccounts' }))
    updateChain(await wallet.request({ method: 'eth_chainId' }))
  } catch (error) {
    walletMessage.value =
      error?.code === 4001 ? 'Wallet connection declined.' : 'Could not connect to the wallet.'
  } finally {
    connecting.value = false
  }
}

async function switchToSepolia() {
  walletMessage.value = ''
  switching.value = true
  try {
    await wallet.request({
      method: 'wallet_switchEthereumChain',
      params: [{ chainId: sepoliaChainId }],
    })
    updateChain(await wallet.request({ method: 'eth_chainId' }))
  } catch (error) {
    if (error?.code === 4902) {
      walletMessage.value = 'Enable test networks in MetaMask and select Sepolia.'
    } else if (error?.code !== 4001) {
      walletMessage.value = 'Could not switch networks. Select Sepolia in MetaMask.'
    }
  } finally {
    switching.value = false
  }
}
</script>

<template>
  <section class="intro">
    <h1>Milestone escrow</h1>
    <p>Manage freelance milestones, change orders, and payment disputes.</p>
  </section>
  <Card title="Wallet">
    <template v-if="account">
      <p class="wallet-address">{{ account }}</p>
      <p v-if="chainId === sepoliaChainId">Connected to Ethereum Sepolia. Use Sepolia ETH.</p>
      <Button v-else :loading="switching" @click="switchToSepolia">Switch to Sepolia</Button>
    </template>
    <Button v-else :loading="connecting" @click="connectWallet">Connect MetaMask</Button>
    <p v-if="walletMessage" role="status">{{ walletMessage }}</p>
  </Card>
  <Card title="Sepolia contracts" class="deployment-card">
    <template v-if="deployment">
      <p v-if="deployment.release">Release {{ deployment.release }}</p>
      <dl>
        <template v-for="name in contractNames" :key="name">
          <dt>{{ name }}</dt>
          <dd class="wallet-address">
            <a
              :href="`https://sepolia.etherscan.io/address/${deployment.contracts[name]}`"
              target="_blank"
              rel="noopener noreferrer"
            >
              {{ deployment.contracts[name] }}
            </a>
          </dd>
        </template>
      </dl>
    </template>
    <p v-else role="status">
      {{ loadingDeployment ? 'Loading deployment…' : 'No deployed addresses are available.' }}
    </p>
  </Card>
</template>
