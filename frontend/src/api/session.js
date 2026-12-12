import { shallowRef } from 'vue'
import { api } from './client.js'

const storageKey = 'milelock.tokens'
const guest = { address: null, user: null }
export const sessionUser = shallowRef(null)
let tokens = readTokens()
let lookup

function readTokens() {
  try {
    const pair = JSON.parse(window.localStorage.getItem(storageKey))
    if (typeof pair?.access === 'string' && typeof pair?.refresh === 'string') return pair
  } catch {
    // Storage can be unavailable.
  }
  return null
}

function saveTokens(session) {
  tokens = session ? { access: session.access_token, refresh: session.refresh_token } : null
  sessionUser.value = session?.user ?? null
  try {
    if (tokens) window.localStorage.setItem(storageKey, JSON.stringify(tokens))
    else window.localStorage.removeItem(storageKey)
  } catch {
    // Keep the current tab working when storage is blocked.
  }
}

function authorize(pair) {
  return pair ? { headers: { Authorization: 'Bearer ' + pair.access } } : undefined
}

export async function walletChallenge(address) {
  const { data } = await api.post('/auth/challenge', { address })
  return data
}

export async function verifyWallet(payload) {
  const { data } = await api.post('/auth/verify', payload, authorize(tokens))
  saveTokens(data)
}

async function resolveSession() {
  const current = tokens
  if (!current) return guest
  const { data } = await api.get('/auth/session', authorize(current))
  if (tokens !== current)
    return { address: sessionUser.value?.wallet_address, user: sessionUser.value }
  if (data.user) {
    sessionUser.value = data.user
    return data
  }
  try {
    const refreshed = (await api.post('/auth/refresh', { refresh_token: current.refresh })).data
    if (tokens === current) saveTokens(refreshed)
    return { address: sessionUser.value?.wallet_address, user: sessionUser.value }
  } catch (error) {
    if (error.response?.status !== 401) throw error
    if (tokens === current) {
      const latest = readTokens()
      if (latest && latest.refresh !== current.refresh) {
        tokens = latest
        const { data: recovered } = await api.get('/auth/session', authorize(latest))
        if (tokens === latest) sessionUser.value = recovered.user
      } else {
        saveTokens(null)
      }
    }
    return { address: sessionUser.value?.wallet_address, user: sessionUser.value }
  }
}

export function getAuthSession() {
  lookup ??= resolveSession().finally(() => {
    lookup = undefined
  })
  return lookup
}

export function syncSessionFromStorage(event) {
  if (event.key !== storageKey && event.key !== null) return
  const latest = readTokens()
  if (latest?.refresh === tokens?.refresh) return
  tokens = latest
  sessionUser.value = null
  if (tokens) {
    void Promise.resolve(lookup)
      .catch(() => {})
      .then(() => getAuthSession())
      .catch(() => {})
  }
}

export async function logoutSession() {
  await lookup?.catch(() => {})
  const current = tokens
  if (current) {
    await api.post('/auth/logout', { refresh_token: current.refresh }, authorize(current))
    if (tokens === current) saveTokens(null)
  }
}
