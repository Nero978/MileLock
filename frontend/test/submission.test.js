import assert from 'node:assert/strict'
import test from 'node:test'
import { dialogLock, useSubmission } from '../src/composables/useSubmission.js'

test('click and Enter share a synchronous lock until the API or wallet completes', async () => {
  const { run, active, busy } = useSubmission()
  const pending = Promise.withResolvers()
  let calls = 0
  const submit = () => {
    calls++
    return pending.promise
  }
  const first = run('rework', submit)
  assert.equal(busy.value, true)
  await run('rework', submit)
  await run('approval', submit)
  assert.equal(calls, 1)
  assert.equal(active.value, 'rework')
  assert.deepEqual(dialogLock(busy.value), {
    cancelBtn: null,
    closeBtn: false,
    closeOnEscKeydown: false,
    closeOnOverlayClick: false,
  })
  pending.resolve('confirmed')
  assert.equal(await first, 'confirmed')
  assert.equal(active.value, null)
  assert.deepEqual(dialogLock(busy.value), {})
})

test('validation exceptions, failed saves and wallet rejection allow retry', async () => {
  const { run, busy } = useSubmission()
  for (const fail of [
    () => {
      throw new Error('validation')
    },
    () => Promise.reject(new Error('network')),
    () => Promise.reject(Object.assign(new Error('cancelled'), { code: 4001 })),
  ]) {
    await assert.rejects(run('profile', fail))
    assert.equal(busy.value, false)
    assert.equal(await run('profile', () => 42), 42)
  }
})
