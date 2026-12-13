import test from 'node:test'
import assert from 'node:assert/strict'
import {
  belongsTo,
  broadcast,
  loadPending,
  pendingKey,
  resolveReceipt,
} from '../src/utils/pendingContent.js'

const sent = { nonce: 5, from: '0xAB', to: '0xCD', data: '0x1234', hash: 'original', value: 0n }
const item = broadcast(
  {
    id: 9,
    author: sent.from,
    kind: 'milestone_terms',
    request: { chain_id: 1, terms: { registry: sent.to, project_id: '7' } },
  },
  sent,
  10,
)
test('milestone survives reload before mining, scoped by network, signer and project', () => {
  const [saved] = loadPending({
    length: 1,
    key: () => pendingKey(item),
    getItem: () => JSON.stringify(item),
  })
  assert.equal(saved.request.tx_hash, 'original')
  assert.ok(belongsTo(saved, 1, '0xab', '0xcd', 7))
  for (const args of [
    [2, '0xab', '0xcd', 7],
    [1, '0xaa', '0xcd', 7],
    [1, '0xab', '0xcd', 8],
    [1, '0xab', '0xcc', 7],
  ])
    assert.ok(!belongsTo(saved, ...args))
})
test('pending and reverted receipts never require another signature', async () => {
  assert.equal(
    await resolveReceipt(
      { getTransactionReceipt: () => null, getBlockNumber: () => 20, getTransactionCount: () => 5 },
      item,
    ),
    null,
  )
  assert.equal(
    (await resolveReceipt({ getTransactionReceipt: () => ({ status: 0 }) }, item)).status,
    0,
  )
})
test('find repriced transaction by sender and nonce, distinguish cancellation', async () => {
  const replacement = { ...sent, hash: 'new' }
  const provider = {
    getTransactionReceipt: (hash) => (hash === 'new' ? { hash, status: 1 } : null),
    getBlockNumber: () => 100,
    getTransactionCount: (_, block) => (block >= 37 ? 6 : 5),
    getBlock: (block) => {
      assert.equal(block, 37)
      return { prefetchedTransactions: [replacement] }
    },
  }
  assert.equal((await resolveReceipt(provider, item)).hash, 'new')
  replacement.data = '0x'
  assert.ok((await resolveReceipt(provider, item)).cancelled)
})
