import assert from 'node:assert/strict'
import { test } from 'node:test'
import { activityHistory, prepareActivity } from '@/utils/activity.js'
import { WorkspaceInputError } from '@/utils/inputs.js'

const milestone = { id: 7n, version: 2n, balance: 10n ** 18n }
const delivery = prepareActivity(
  'delivery',
  { summary: 'Build 1', links: 'https://example.org/build' },
  milestone,
)
const reviewed = { ...milestone, deliveryHash: delivery.digest }

function confirmed(action, tx) {
  return {
    content: {
      kind: action.kind,
      status: 'confirmed',
      payload: action.fields,
      content_hash: action.digest,
      tx_hash: tx,
    },
    chain_digest: action.args.at(-1),
  }
}

test('delivery matches Python ABI and approval/rework target the reviewed digest', () => {
  assert.equal(
    delivery.digest,
    '0x44d9a1ab4f5766fa49a2b6a934aea39ac2e11b3d26a094e1050953e7a61568fb',
  )
  assert.deepEqual(delivery.args, [7n, 2n, delivery.digest])
  const feedback = prepareActivity('rework', { summary: 'Add chart' }, reviewed)
  assert.deepEqual(feedback.args, [7n, delivery.digest])
  assert.notEqual(feedback.digest, delivery.digest)
  const next = prepareActivity('delivery', { summary: 'Build 2' }, reviewed)
  const rows = [confirmed(delivery, 'a'), confirmed(feedback, 'b'), confirmed(next, 'c')]
  const { entries, current } = activityHistory(rows, next.digest)
  assert.equal(current.version, 2)
  assert.equal(entries[0].fields.summary, 'Build 1')
  assert.equal(entries[1].fields.summary, 'Add chart')
  assert.deepEqual(
    prepareActivity('approval', {}, { ...reviewed, deliveryHash: next.digest }).args,
    [7n, next.digest],
  )
  assert.equal(activityHistory(rows, delivery.digest).current, undefined)
})

test('two identical submissions stay distinct and a tampered current version never falls back', () => {
  const first = confirmed(delivery, 'a'),
    second = confirmed(delivery, 'b')
  assert.equal(activityHistory([first, second], delivery.digest).current.version, 2)
  second.content.payload = { ...delivery.fields, summary: 'tampered' }
  const result = activityHistory([first, second], delivery.digest)
  assert.equal(result.current, undefined)
  assert.equal(result.entries[1].fields, null)
})

test('a resubmission with unchanged text has its own digest before the original syncs', () => {
  const form = { summary: 'Build 1', links: 'https://example.org/build' }
  const first = prepareActivity('delivery', { ...form, submissionId: 'first' }, milestone)
  const second = prepareActivity('delivery', { ...form, submissionId: 'second' }, milestone)
  const original = confirmed(first, 'a')
  assert.equal(first.digest, '0xba4a03ee520f380775d8c6c939f9db30eb50006ecffcac7dc3d7cff153006d97')
  assert.notEqual(first.digest, second.digest)
  assert.equal(activityHistory([original], second.digest).current, undefined)
  assert.equal(
    activityHistory([original, confirmed(second, 'b')], second.digest).current.version,
    2,
  )
})

test('opening and appending evidence preserve original links and detect a wrong event', () => {
  const form = { summary: ' proof ', links: 'https://example.org/proof' }
  const first = prepareActivity('evidence', form, reviewed, true)
  const second = prepareActivity('evidence', form, reviewed)
  assert.equal(first.method, 'openDispute')
  assert.equal(second.method, 'submitEvidence')
  assert.deepEqual(second.args, [7n, first.digest])
  form.links = ''
  assert.equal(first.fields.links, 'https://example.org/proof')
  const row = confirmed(first, 'x')
  row.chain_digest = delivery.digest
  assert.equal(activityHistory([row]).entries[0].valid, false)
})
test('ruling encodes refund, split and full payment in wei and requires an explanation', () => {
  for (const [amount, share] of [
    ['0', 0n],
    ['0.25', milestone.balance / 4n],
    ['1', milestone.balance],
  ]) {
    const action = prepareActivity('ruling', { summary: 'reviewed', amount }, milestone)
    assert.deepEqual(action.args, [7n, share])
    assert.equal(action.fields.share, String(share))
  }
  assert.throws(
    () => prepareActivity('ruling', { summary: ' ', amount: '0' }, milestone),
    WorkspaceInputError,
  )
  assert.throws(
    () => prepareActivity('ruling', { summary: 'ok', amount: '1.1' }, milestone),
    WorkspaceInputError,
  )
})
