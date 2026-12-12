import assert from 'node:assert/strict'
import { test } from 'node:test'

function accessToken(exp, ver = 2) {
  const body = Buffer.from(JSON.stringify({ exp, ver, sid: 'session-1' })).toString('base64url')
  return 'header.' + body + '.signature'
}

test('restores the profile once, replaces legacy access, retries one 401 and logs out', async (t) => {
  const now = Math.floor(Date.now() / 1000)
  const first = accessToken(now + 600)
  const legacy = accessToken(now + 43200, 1)
  const second = accessToken(now + 599)
  const third = accessToken(now + 598)
  const storageKey = 'milelock.tokens'
  const storage = new Map([
    [storageKey, JSON.stringify({ access: first, refresh: 'first-refresh' })],
  ])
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
  const { getAuthSession, logoutSession, sessionUser, syncSessionFromStorage } =
    await import('../src/api/session.js')
  const user = { id: 1, wallet_address: '0x123', nickname: 'MileLock', email: null }
  const calls = []
  t.mock.property(api.defaults, 'adapter', async (config) => {
    calls.push(config.url)
    const bearer = config.headers.get('Authorization')
    let data
    if (config.url === '/auth/session') {
      assert.equal(bearer, 'Bearer ' + first)
      data = { user, address: user.wallet_address }
    } else if (config.url === '/auth/refresh') {
      const { refresh_token } = JSON.parse(config.data)
      data =
        refresh_token === 'legacy-refresh'
          ? { user, access_token: second, refresh_token: 'second-refresh' }
          : { user, access_token: third, refresh_token: 'third-refresh' }
    } else if (config.url === '/protected') {
      if (bearer === 'Bearer ' + second) {
        throw Object.assign(new Error('Unauthorized'), { config, response: { status: 401 } })
      }
      assert.equal(bearer, 'Bearer ' + third)
      data = 'ok'
    } else if (config.url === '/auth/logout') {
      assert.equal(bearer, 'Bearer ' + third)
      assert.deepEqual(JSON.parse(config.data), { refresh_token: 'third-refresh' })
    } else {
      assert.fail('Unexpected request: ' + config.url)
    }
    return { data, status: 200, statusText: 'OK', headers: {}, config }
  })

  await Promise.all([getAuthSession(), getAuthSession()])
  await getAuthSession()
  assert.deepEqual(calls, ['/auth/session'])

  storage.set(storageKey, JSON.stringify({ access: legacy, refresh: 'legacy-refresh' }))
  syncSessionFromStorage({ key: storageKey })
  await Promise.all([getAuthSession(), getAuthSession()])
  assert.deepEqual(calls, ['/auth/session', '/auth/refresh'])
  assert.deepEqual(JSON.parse(storage.get(storageKey)), {
    access: second,
    refresh: 'second-refresh',
  })

  const results = await Promise.all([
    api.get('/protected', { milelockAuth: true }),
    api.get('/protected', { milelockAuth: true }),
  ])
  assert.deepEqual(
    results.map(({ data }) => data),
    ['ok', 'ok'],
  )
  assert.equal(calls.filter((path) => path === '/auth/refresh').length, 2)
  assert.equal(calls.filter((path) => path === '/protected').length, 4)
  assert.deepEqual(sessionUser.value, user)
  await logoutSession()
  assert.equal(sessionUser.value, null)
  assert.equal(storage.has(storageKey), false)
})
