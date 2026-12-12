<script setup>
import { Button, Card } from 'tdesign-vue-next'
import { onMounted, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n({ useScope: 'global' })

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
    walletMessage.value = 'wallet.connectionRequired'
  }
})

onUnmounted(() => {
  wallet?.removeListener?.('accountsChanged', updateAccount)
  wallet?.removeListener?.('chainChanged', updateChain)
})

async function connectWallet() {
  walletMessage.value = ''
  if (!wallet) {
    walletMessage.value = 'wallet.walletMissing'
    return
  }
  connecting.value = true
  try {
    updateAccount(await wallet.request({ method: 'eth_requestAccounts' }))
    updateChain(await wallet.request({ method: 'eth_chainId' }))
  } catch (error) {
    walletMessage.value =
      error?.code === 4001 ? 'wallet.connectionDeclined' : 'wallet.connectionFailed'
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
      walletMessage.value = 'wallet.enableTestnets'
    } else if (error?.code !== 4001) {
      walletMessage.value = 'wallet.switchFailed'
    }
  } finally {
    switching.value = false
  }
}
</script>

<template>
  <section class="intro">
    <h1>{{ t('home.title') }}</h1>
    <p>{{ t('home.description') }}</p>
  </section>
  <Card :title="t('wallet.title')">
    <template v-if="account">
      <p class="wallet-address">{{ account }}</p>
      <p v-if="chainId === sepoliaChainId">{{ t('wallet.connected') }}</p>
      <Button v-else :loading="switching" @click="switchToSepolia">{{
        t('wallet.switchToSepolia')
      }}</Button>
    </template>
    <Button v-else :loading="connecting" @click="connectWallet">{{ t('wallet.connect') }}</Button>
    <p v-if="walletMessage" role="status">{{ t(walletMessage) }}</p>
  </Card>
  <Card :title="t('deployment.title')" class="deployment-card">
    <template v-if="deployment">
      <p v-if="deployment.release">
        {{ t('deployment.release', { version: deployment.release }) }}
      </p>
      <dl>
        <template v-for="name in contractNames" :key="name">
          <dt>{{ t(`deployment.contracts.${name}`) }}</dt>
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
      {{ t(loadingDeployment ? 'deployment.loading' : 'deployment.unavailable') }}
    </p>
  </Card>
</template>
