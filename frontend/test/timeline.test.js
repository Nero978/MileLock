import assert from 'node:assert/strict'
import { test } from 'node:test'
import { effectScope, nextTick, reactive } from 'vue'
import { useProjectTimeline } from '@/composables/useProjectTimeline.js'

function page(items, extra = {}) {
  return {
    items,
    next_cursor: null,
    indexed_through: 55,
    sync_state: 'idle',
    retry_in: 0,
    ...extra,
  }
}

function mount(t, fetchPage) {
  const props = reactive({ registry: 'registry', projectId: '1' })
  const scope = effectScope()
  t.after(() => scope.stop())
  const timeline = scope.run(() => useProjectTimeline(props, fetchPage))
  return { props, scope, ...timeline }
}

test('shows cached items, polls read-only until complete and appends older pages', async (t) => {
  t.mock.timers.enable({ apis: ['setTimeout', 'setInterval'] })
  const calls = []
  const pages = [
    page(['cached'], { sync_state: 'running' }),
    page(['new'], { next_cursor: '12:1', retry_in: 30 }),
    page(['older']),
  ]
  const view = mount(t, async (...args) => {
    calls.push(args)
    return pages.shift()
  })
  await nextTick()
  assert.deepEqual(view.entries.value, ['cached'])
  t.mock.timers.tick(2000)
  await nextTick()
  assert.equal(view.syncState.value, 'idle')
  assert.equal(view.retryIn.value, 30)
  await view.load(view.next.value)
  assert.deepEqual(view.entries.value, ['new', 'older'])
  t.mock.timers.tick(60000)
  assert.equal(view.retryIn.value, 0)
  assert.deepEqual(
    calls.map((args) => args.slice(2)),
    [
      [undefined, true],
      [undefined, false],
      ['12:1', false],
    ],
  )
})

test('discard responses from a previous project or after leaving the timeline', async (t) => {
  const pending = []
  const view = mount(t, () => new Promise((resolve) => pending.push(resolve)))
  view.props.projectId = '2'
  await nextTick()
  pending[1](page(['current']))
  await nextTick()
  pending[0](page(['previous']))
  await nextTick()
  assert.deepEqual(view.entries.value, ['current'])
  view.props.registry = 'new'
  await nextTick()
  assert.deepEqual(view.entries.value, [])
  view.scope.stop()
  pending[2](page(['late']))
  await nextTick()
  assert.deepEqual(view.entries.value, [])
})

test('retry preserves hash-only records on transient failures and clears data on loss of access', async (t) => {
  const item = { details: { digest: '0x123' }, content: null }
  let status
  const view = mount(t, async () => {
    if (status) throw Object.assign(new Error(), { response: { status } })
    return page([item])
  })
  await nextTick()
  status = 503
  await view.load()
  assert.equal(view.failed.value, true)
  assert.deepEqual(view.entries.value, [item])
  status = 0
  await view.load()
  assert.equal(view.failed.value, false)
  status = 403
  await view.load()
  assert.deepEqual(view.entries.value, [])
  assert.equal(view.next.value, null)
  assert.equal(view.indexedThrough.value, null)
})

test('stops polling when the timeline closes', async (t) => {
  t.mock.timers.enable({ apis: ['setTimeout'] })
  let calls = 0
  const view = mount(t, async () => {
    calls++
    return page([], { sync_state: 'running' })
  })
  await nextTick()
  view.scope.stop()
  t.mock.timers.tick(30000)
  assert.equal(calls, 1)
})
