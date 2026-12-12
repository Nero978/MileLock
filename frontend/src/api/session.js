import { shallowRef } from 'vue'
import { api } from './client.js'

const storageKey = 'milelock.tokens'
const guest = { address: null, user: null }
export const sessionUser = shallowRef(null)
let tokens = readTokens()
let lookup
let refreshLookup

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

// These unverified claims only guide client-side refresh and navigation.
function accessClaims(pair) {
  try {
    return JSON.parse(atob(pair.access.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')))
  } catch {
    return null
  }
}

function accessIsCurrent(pair) {
  const claims = accessClaims(pair)
  return claims?.ver === 2 && Number.isInteger(claims.exp) && claims.exp * 1000 > Date.now()
}

function sameSession(first, second) {
  const id = accessClaims(first)?.sid
  return Boolean(id && id === accessClaims(second)?.sid)
}

function signedIn() {
  const user = sessionUser.value
  return user ? { address: user.wallet_address, user } : guest
}

function authorize(pair) {
  return pair ? { headers: { Authorization: 'Bearer ' + pair.access } } : undefined
}

export async function walletChallenge(address) {
  return (await api.post('/auth/challenge', { address })).data
}

export async function verifyWallet(payload) {
  const { data } = await api.post('/auth/verify', payload, authorize(tokens))
  saveTokens(data)
}

async function rotate(current) {
  try {
    const { data } = await api.post('/auth/refresh', { refresh_token: current.refresh })
    if (tokens === current) saveTokens(data)
  } catch (error) {
    if (error.response?.status !== 401) throw error
    if (tokens === current) {
      const latest = readTokens()
      if (sameSession(current, latest) && latest.refresh !== current.refresh) {
        tokens = latest
        sessionUser.value = null
      } else {
        saveTokens(null)
      }
    }
  }
}

async function refresh(current) {
  if (current === tokens) {
    if (refreshLookup?.pair !== current) {
      const pending = { pair: current }
      pending.promise = rotate(current).finally(() => {
        if (refreshLookup === pending) refreshLookup = undefined
      })
      refreshLookup = pending
    }
    await refreshLookup.promise
  }
  return sameSession(current, tokens) && accessIsCurrent(tokens) ? tokens : null
}

async function resolveSession() {
  let current = tokens
  if (!current) return guest
  if (!accessIsCurrent(current)) current = await refresh(current)
  if (!current || tokens !== current) return signedIn()
  if (sessionUser.value) return signedIn()

  const { data } = await api.get('/auth/session', { milelockAuth: true })
  if (tokens === current) sessionUser.value = data.user
  return signedIn()
}

// Protected callers opt in so public routes and refresh requests never retry.
api.interceptors.request.use(async (config) => {
  if (!config.milelockAuth || config.milelockRetried) return config
  const current = tokens
  const pair = current && (accessIsCurrent(current) ? current : await refresh(current))
  if (pair) config.headers.set('Authorization', 'Bearer ' + pair.access)
  return config
})

api.interceptors.response.use(undefined, async (error) => {
  const config = error.config
  if (error.response?.status !== 401 || !config?.milelockAuth || config.milelockRetried) {
    throw error
  }
  const original = config.headers.get('Authorization')?.slice('Bearer '.length)
  const current = tokens
  if (!current || !sameSession({ access: original }, current)) throw error
  const renewed =
    original !== current.access && accessIsCurrent(current) ? current : await refresh(current)
  if (!renewed) throw error
  config.headers.set('Authorization', 'Bearer ' + renewed.access)
  config.milelockRetried = true
  return api.request(config)
})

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
  const knownUser = sameSession(latest, tokens) ? sessionUser.value : null
  tokens = latest
  sessionUser.value = knownUser
  if (tokens && !knownUser) {
    void Promise.resolve(lookup)
      .catch(() => {})
      .then(() => getAuthSession())
      .catch(() => {})
  }
}

export async function logoutSession() {
  const current = tokens
  if (!current) return
  await lookup?.catch(() => {})
  await refreshLookup?.promise.catch(() => {})
  const latest = tokens
  if (latest !== current && !sameSession(current, latest)) return
  await api.post('/auth/logout', { refresh_token: latest.refresh }, authorize(latest))
  if (tokens === latest) saveTokens(null)
}
