import assert from 'node:assert/strict'
import { test } from 'node:test'

test('stores the JWT pair, refreshes once, and clears it on logout', async (t) => {
  const storage = new Map()
  globalThis.window = {
    localStorage: {
      getItem: (key) => storage.get(key) ?? null,
      setItem: (key, value) => storage.set(key, value),
      removeItem: (key) => storage.delete(key),
    },
  }
  t.after(() => {
    delete globalThis.window
  })
  const { api } = await import('../src/api/client.js')
  const { getAuthSession, logoutSession, sessionUser, verifyWallet } =
    await import('../src/api/session.js')
  const user = { id: 1, wallet_address: '0x123', nickname: 'MileLock', email: null }
  const calls = []
  t.mock.property(api.defaults, 'adapter', async (config) => {
    calls.push(config.url)
    const data = {
      '/auth/verify': { user, access_token: 'first-access', refresh_token: 'first-refresh' },
      '/auth/session': { address: null, user: null },
      '/auth/refresh': { user, access_token: 'second-access', refresh_token: 'second-refresh' },
      '/auth/logout': null,
    }[config.url]
    if (config.url === '/auth/session')
      assert.equal(config.headers.get('Authorization'), 'Bearer first-access')
    if (config.url === '/auth/refresh')
      assert.deepEqual(JSON.parse(config.data), { refresh_token: 'first-refresh' })
    if (config.url === '/auth/logout') {
      assert.equal(config.headers.get('Authorization'), 'Bearer second-access')
      assert.deepEqual(JSON.parse(config.data), { refresh_token: 'second-refresh' })
    }
    return { data, status: 200, statusText: 'OK', headers: {}, config }
  })

  await verifyWallet({ nonce: 'test', signature: 'test' })
  assert.deepEqual(JSON.parse(storage.get('milelock.tokens')), {
    access: 'first-access',
    refresh: 'first-refresh',
  })
  await Promise.all([getAuthSession(), getAuthSession()])
  assert.deepEqual(JSON.parse(storage.get('milelock.tokens')), {
    access: 'second-access',
    refresh: 'second-refresh',
  })
  assert.deepEqual(sessionUser.value, user)
  await logoutSession()
  assert.equal(sessionUser.value, null)
  assert.equal(storage.has('milelock.tokens'), false)
  assert.deepEqual(calls, ['/auth/verify', '/auth/session', '/auth/refresh', '/auth/logout'])
})
