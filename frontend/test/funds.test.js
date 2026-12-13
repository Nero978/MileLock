import assert from 'node:assert/strict'
import { test } from 'node:test'
import { effectScope, ref, nextTick } from 'vue'
import { useFunds } from '@/composables/useFunds.js'
import { getContracts } from '@/contracts/milelock.js'
import { hasWithdrawal, fundFilters, waitForWithdrawal } from '@/utils/funds.js'

const first = { account: '0xAA', registry: 'registry', view: 'transactions', filters: {} }
const tick = () => new Promise((resolve) => setImmediate(resolve))
function mount(t, fetchData) {
  const scope = effectScope()
  t.after(() => scope.stop())
  const context = ref(first)
  return { context, ...scope.run(() => useFunds(context, fetchData)) }
}

test('ledger paging keeps wei exact and only refreshes on the first page', async (t) => {
  const calls = []
  const ledger = mount(t, async (path, params) => {
    calls.push([path, params.refresh])
    return {
      account: '0xaa',
      incoming: '9007199254740993',
      sync_state: 'idle',
      items: [params.before ? 'older' : 'new'],
      next_cursor: params.before ? null : '9:3',
    }
  })
  await tick()
  await ledger.load(ledger.next.value)
  assert.deepEqual(ledger.rows.value, ['new', 'older'])
  assert.equal(ledger.summary.value.incoming, '9007199254740993')
  assert.deepEqual(calls, [
    ['summary', true],
    ['transactions', false],
    ['transactions', false],
  ])
  assert.equal(ledger.next.value, null)
})

test('late requests cannot reveal another wallet’s rows or totals', async (t) => {
  const pending = Promise.withResolvers()
  const ledger = mount(t, () => pending.promise)
  ledger.context.value = { ...first, account: '0xBB' }
  await nextTick()
  pending.resolve({ account: '0xAA', items: ['private'] })
  await tick()
  assert.equal(ledger.failed.value, true)
  assert.deepEqual(ledger.rows.value, [])
  assert.equal(ledger.summary.value, null)
  ledger.context.value = null
  await nextTick()
  assert.equal(ledger.loading.value, false)
})

test('date filters include the whole local end date and preserve large project IDs', () => {
  const project = '9007199254740993'
  assert.deepEqual(fundFilters('refund', project, '2026-12-31', '2026-12-31'), {
    kind: 'refund',
    project_id: project,
    since: +new Date(2026, 11, 31) / 1000,
    until: +new Date(2027, 0, 1) / 1000,
  })
  assert.deepEqual(fundFilters('', '', '', ''), {})
})

test('withdrawal awaits one confirmation and keeps the mined replacement hash', async () => {
  const receipt = { hash: 'replacement', status: 1 }
  assert.equal(
    await waitForWithdrawal({
      wait: async (n) => {
        assert.equal(n, 1)
        return receipt
      },
    }),
    receipt,
  )
  const replaced = (cancelled, status = 1) => ({
    wait: async () => {
      throw Object.assign(new Error(), {
        code: 'TRANSACTION_REPLACED',
        cancelled,
        receipt: { ...receipt, status },
      })
    },
  })
  assert.deepEqual(await waitForWithdrawal(replaced(false)), receipt)
  await assert.rejects(waitForWithdrawal(replaced(true)))
  await assert.rejects(waitForWithdrawal(replaced(false, 0)))
})

test('withdrawal confirmation checks the escrow event even for a wallet executor', () => {
  const address = (n) => '0x' + String(n).repeat(40)
  const { escrow } = getContracts(
    {
      ProjectRegistry: address(1),
      MilestoneEscrow: address(2),
      ChangeOrderManager: address(3),
      DisputeResolution: address(4),
    },
    null,
  )
  const log = {
    address: escrow.target,
    ...escrow.interface.encodeEventLog(escrow.interface.getEvent('Withdrawal'), [address(5), 123n]),
  }
  const receipt = { type: 4, to: address(6), status: 1, logs: [log] }
  assert.equal(hasWithdrawal(receipt, escrow, address(5)), true)
  assert.equal(hasWithdrawal(receipt, escrow, address(6)), false)
  for (const logs of [[], [{ ...log, removed: true }], [{ ...log, address: address(6) }]]) {
    assert.equal(hasWithdrawal({ ...receipt, logs }, escrow, address(5)), false)
  }
})
