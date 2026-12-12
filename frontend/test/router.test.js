import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createAuthGuard } from '../src/router/guards.js'

test('allows the public home and status routes without checking a session', async () => {
  const guard = createAuthGuard(() => {
    throw new Error('Public routes should not check a session')
  })

  assert.equal(await guard({ meta: {}, name: 'home' }), true)
  assert.equal(await guard({ meta: {}, name: 'status' }), true)
})

test('redirects an unauthenticated protected route to login with its destination', async () => {
  const guard = createAuthGuard(async () => ({ address: null }))
  const result = await guard({
    meta: { requiresAuth: true },
    name: 'projects',
    fullPath: '/projects?project=12',
  })

  assert.deepEqual(result, {
    name: 'login',
    query: { redirect: '/projects?project=12' },
  })
})

test('returns authenticated users to a safe internal destination', async () => {
  const guard = createAuthGuard(async () => ({ address: '0x1234' }))

  assert.equal(
    await guard({ meta: {}, name: 'login', query: { redirect: '/projects' } }),
    '/projects',
  )
  assert.equal(
    await guard({ meta: {}, name: 'login', query: { redirect: '//example.com' } }),
    '/dashboard',
  )
})

test('fails closed and flags session service errors on protected routes', async () => {
  const guard = createAuthGuard(async () => {
    throw new Error('Session service unavailable')
  })

  assert.deepEqual(
    await guard({ meta: { requiresAuth: true }, name: 'projects', fullPath: '/projects' }),
    {
      name: 'login',
      query: { redirect: '/projects', authError: 'unavailable' },
    },
  )
})
