import assert from 'node:assert/strict'
import { test } from 'node:test'
import { getContracts, readSettlement } from '@/contracts/milelock.js'

const address = (part) => '0x' + part.repeat(40)
const addresses = {
  ProjectRegistry: address('1'),
  MilestoneEscrow: address('2'),
  ChangeOrderManager: address('3'),
  DisputeResolution: address('4'),
}
const milestone = { id: 7n, amount: 100n }
const tx = '0x' + 'ab'.repeat(32)
const { escrow, disputes } = getContracts(addresses, null)

function event(contract, name, data) {
  const abi = contract.interface
  return { address: contract.target, ...abi.encodeEventLog(abi.getEvent(name), data) }
}

function receipt(client, freelancer, kind = 'ruling') {
  const logs = [event(escrow, 'Settled', [milestone.id, client, freelancer])]
  if (kind === 'ruling') logs.push(event(disputes, 'RulingIssued', [milestone.id, freelancer]))
  return { hash: tx, status: 1, to: (kind === 'ruling' ? disputes : escrow).target, logs }
}

function read(result, kind = 'ruling') {
  return readSettlement({ getTransactionReceipt: async () => result }, addresses, milestone, {
    kind,
    tx,
  })
}

test('reads refund, payout and split amounts from the confirmed ruling receipt', async () => {
  for (const freelancer of [0n, 100n, 60n]) {
    const client = milestone.amount - freelancer
    assert.deepEqual(await read(receipt(client, freelancer)), { tx, client, freelancer })
  }
  assert.deepEqual(await read(receipt(0n, 100n, 'approval'), 'approval'), {
    tx,
    client: 0n,
    freelancer: 100n,
  })
})

test('rejects unsuccessful, unrelated or inconsistent settlement receipts', async () => {
  assert.equal(await read(null), null)
  assert.equal(await read({ ...receipt(40n, 60n), status: 0 }), null)
  assert.equal(await read({ ...receipt(40n, 60n), hash: '0x' + 'cc'.repeat(32) }), null)
  assert.equal(await read(receipt(39n, 60n)), null)
  assert.equal(await read(receipt(40n, 60n, 'approval'), 'approval'), null)

  const settled = receipt(40n, 60n)
  settled.logs[1] = event(disputes, 'RulingIssued', [milestone.id, 50n])
  assert.equal(await read(settled), null)
  settled.logs[1] = event(disputes, 'RulingIssued', [8n, 60n])
  assert.equal(await read(settled), null)
  settled.logs[1] = {
    ...event(disputes, 'RulingIssued', [milestone.id, 60n]),
    address: address('5'),
  }
  assert.equal(await read(settled), null)
})

test('type 4 executor rulings require unique matching events from both contracts', async () => {
  const wrapped = { ...receipt(60n, 40n), type: 4, to: address('5') }
  assert.deepEqual(await read(wrapped), { tx, client: 60n, freelancer: 40n })
  assert.equal(await read({ ...wrapped, type: 2 }), null)
  const [settled, ruling] = wrapped.logs
  for (const logs of [
    [settled],
    [ruling],
    [settled, ruling, ruling],
    [settled, { ...ruling, address: wrapped.to }],
    [{ ...settled, removed: true }, ruling],
    [settled, event(disputes, 'RulingIssued', [milestone.id, 41n])],
  ]) {
    assert.equal(await read({ ...wrapped, logs }), null)
  }
  const approval = { ...receipt(0n, 100n, 'approval'), type: 4, to: wrapped.to }
  assert.equal(await read(approval, 'approval'), null)
})
