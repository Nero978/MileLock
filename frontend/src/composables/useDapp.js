import { hexlify, toUtf8Bytes } from 'ethers'
import { computed, inject, onMounted, onUnmounted, provide, ref } from 'vue'
import {
  getAuthSession,
  logoutSession,
  sessionUser,
  syncSessionFromStorage,
  verifyWallet,
  walletChallenge,
} from '../api/session.js'
import { chainId, isDeployment } from '../contracts/milelock.js'

import { getWalletIssue } from './walletIssue.js'

const dappKey = Symbol('milelock')

export { getAuthSession }

export function provideDapp() {
  const wallet = window.ethereum
  const account = ref('')
  const walletReady = ref(false)
  const network = ref('')
  const walletMessage = ref('')
  const connecting = ref(false)
  const switching = ref(false)
  const signingIn = ref(false)
  const authenticated = computed(() => Boolean(sessionUser.value))
  const walletMatchesSession = computed(() =>
    Boolean(
      account.value &&
      sessionUser.value?.wallet_address?.toLowerCase() === account.value.toLowerCase(),
    ),
  )
  const deployment = ref(null)
  const loadingDeployment = ref(true)
  const onSepolia = computed(() => network.value === '0x' + chainId.toString(16))

  const walletIssue = computed(() =>
    getWalletIssue({
      ready: walletReady.value,
      account: account.value,
      onSepolia: onSepolia.value,
      matchesSession: walletMatchesSession.value,
    }),
  )

  async function signIn() {
    walletMessage.value = ''
    const address = account.value
    if (!address || !onSepolia.value || signingIn.value) return
    signingIn.value = true
    try {
      const { nonce, message } = await walletChallenge(address)
      if (account.value !== address || !onSepolia.value) return
      const signature = await wallet.request({
        method: 'personal_sign',
        params: [hexlify(toUtf8Bytes(message)), address],
      })
      if (account.value !== address || !onSepolia.value) return
      await verifyWallet({ nonce, signature })
    } catch (error) {
      walletMessage.value =
        error?.code === 4001
          ? 'work.auth.declined'
          : error?.response?.status === 503
            ? 'work.auth.unavailable'
            : 'work.auth.failed'
    } finally {
      signingIn.value = false
    }
  }

  async function signOut() {
    try {
      await logoutSession()
      walletMessage.value = ''
    } catch {
      walletMessage.value = 'work.auth.failed'
    }
  }

  function updateAccount(accounts) {
    account.value = accounts[0] ?? ''
  }

  function updateNetwork(value) {
    network.value = value.toLowerCase()
  }

  function handleDisconnect() {
    account.value = ''
    network.value = ''
  }

  async function loadDeployment() {
    try {
      const response = await fetch('/deployment.json', { cache: 'no-store' })
      if (!response.ok) return
      const manifest = await response.json()
      if (isDeployment(manifest)) deployment.value = manifest
    } catch {
      deployment.value = null
    } finally {
      loadingDeployment.value = false
    }
  }

  async function connectWallet() {
    walletMessage.value = ''
    if (!wallet) {
      walletMessage.value = 'wallet.walletMissing'
      return
    }
    connecting.value = true
    try {
      updateAccount(await wallet.request({ method: 'eth_requestAccounts' }))
      updateNetwork(await wallet.request({ method: 'eth_chainId' }))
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
        params: [{ chainId: '0x' + chainId.toString(16) }],
      })
      updateNetwork(await wallet.request({ method: 'eth_chainId' }))
    } catch (error) {
      if (error?.code === 4902) walletMessage.value = 'wallet.enableTestnets'
      else if (error?.code !== 4001) walletMessage.value = 'wallet.switchFailed'
    } finally {
      switching.value = false
    }
  }

  onMounted(async () => {
    void loadDeployment()
    window.addEventListener('storage', syncSessionFromStorage)
    void getAuthSession().catch(() => {})
    if (!wallet) {
      walletReady.value = true
      return
    }
    wallet.on?.('accountsChanged', updateAccount)
    wallet.on?.('chainChanged', updateNetwork)
    wallet.on?.('disconnect', handleDisconnect)
    try {
      const [accounts, chain] = await Promise.all([
        wallet.request({ method: 'eth_accounts' }),
        wallet.request({ method: 'eth_chainId' }),
      ])
      updateAccount(accounts)
      updateNetwork(chain)
    } catch {
      walletMessage.value = 'wallet.connectionRequired'
    } finally {
      walletReady.value = true
    }
  })

  onUnmounted(() => {
    window.removeEventListener('storage', syncSessionFromStorage)
    wallet?.removeListener?.('accountsChanged', updateAccount)
    wallet?.removeListener?.('chainChanged', updateNetwork)
    wallet?.removeListener?.('disconnect', handleDisconnect)
  })

  const dapp = {
    account,
    onSepolia,
    wallet,
    walletReady,
    walletMessage,
    walletIssue,
    connecting,
    switching,
    connectWallet,
    switchToSepolia,
    deployment,
    loadingDeployment,
    authenticated,
    walletMatchesSession,
    signingIn,
    signIn,
    signOut,
  }
  provide(dappKey, dapp)
  return dapp
}

export function useDapp() {
  return inject(dappKey)
}
