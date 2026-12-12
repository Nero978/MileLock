import { hexlify, toUtf8Bytes } from 'ethers'
import { computed, inject, onMounted, onUnmounted, provide, ref } from 'vue'
import { chainId, isDeployment } from './contracts.js'

const dappKey = Symbol('milelock')

async function authRequest(path, body) {
  const response = await fetch('/api/auth/' + path, {
    cache: 'no-store',
    ...(body === undefined
      ? {}
      : {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        }),
  })
  if (!response.ok) {
    const error = new Error('Wallet login request failed')
    error.status = response.status
    throw error
  }
  return response.status === 204 ? null : response.json()
}

export function getAuthSession() {
  return authRequest('session')
}

export function provideDapp() {
  const wallet = window.ethereum
  const account = ref('')
  const network = ref('')
  const walletMessage = ref('')
  const connecting = ref(false)
  const switching = ref(false)
  const sessionAddress = ref(null)
  let sessionVersion = 0
  const signingIn = ref(false)
  const authenticated = computed(() =>
    Boolean(account.value && sessionAddress.value?.toLowerCase() === account.value.toLowerCase()),
  )
  const deployment = ref(null)
  const loadingDeployment = ref(true)
  const onSepolia = computed(() => network.value === '0x' + chainId.toString(16))

  async function signIn() {
    walletMessage.value = ''
    const address = account.value
    if (!address || !onSepolia.value || signingIn.value) return
    signingIn.value = true
    const version = ++sessionVersion
    try {
      const { nonce, message } = await authRequest('challenge', { address })
      if (account.value !== address || !onSepolia.value) return
      const signature = await wallet.request({
        method: 'personal_sign',
        params: [hexlify(toUtf8Bytes(message)), address],
      })
      if (account.value !== address || !onSepolia.value) return
      const session = await authRequest('verify', { nonce, signature })
      if (version === sessionVersion) sessionAddress.value = session.address
    } catch (error) {
      walletMessage.value =
        error?.code === 4001
          ? 'work.auth.declined'
          : error?.status === 503
            ? 'work.auth.unavailable'
            : 'work.auth.failed'
    } finally {
      signingIn.value = false
    }
  }

  async function signOut() {
    const version = ++sessionVersion
    try {
      await authRequest('logout', {})
      if (version === sessionVersion) sessionAddress.value = null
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
    const version = sessionVersion
    void getAuthSession()
      .then((session) => {
        if (version === sessionVersion) sessionAddress.value = session.address
      })
      .catch(() => {})
    if (!wallet) return
    wallet.on?.('accountsChanged', updateAccount)
    wallet.on?.('chainChanged', updateNetwork)
    try {
      const [accounts, chain] = await Promise.all([
        wallet.request({ method: 'eth_accounts' }),
        wallet.request({ method: 'eth_chainId' }),
      ])
      updateAccount(accounts)
      updateNetwork(chain)
    } catch {
      walletMessage.value = 'wallet.connectionRequired'
    }
  })

  onUnmounted(() => {
    wallet?.removeListener?.('accountsChanged', updateAccount)
    wallet?.removeListener?.('chainChanged', updateNetwork)
  })

  const dapp = {
    account,
    onSepolia,
    wallet,
    walletMessage,
    connecting,
    switching,
    connectWallet,
    switchToSepolia,
    deployment,
    loadingDeployment,
    authenticated,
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
