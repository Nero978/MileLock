import test from 'node:test'
import assert from 'node:assert/strict'
import { ZeroHash } from 'ethers'
import { explorerUrl, states } from '@/contracts/milelock.js'
import { projectTabs, tabQuery } from '@/utils/projectTabs.js'
import { milestoneActions } from '@/utils/milestoneActions.js'

test('project and drawer tabs restore deep links and preserve unrelated filters', () => {
  for (const project of ['overview', 'milestones', 'timeline']) {
    const query = tabQuery({ filter: 'mine' }, project)
    assert.equal(projectTabs(query, true).project, project)
  }
  for (const milestone of ['terms', 'delivery', 'changes', 'disputes']) {
    const query = tabQuery({ filter: 'mine' }, 'timeline', 4n, milestone)
    assert.deepEqual(projectTabs(query, true), { project: 'timeline', milestone })
    const closed = tabQuery(query, 'timeline')
    assert.equal(closed.filter, 'mine')
    assert.equal(closed.milestone, undefined)
    assert.equal(closed.tab, 'timeline')
  }
  assert.deepEqual(projectTabs({ milestone: '2', tab: 'delivery' }, true), {
    project: 'milestones',
    milestone: 'delivery',
  })
  assert.equal(projectTabs({ tab: 'timeline' }, false).project, 'overview')
  assert.equal(projectTabs({ tab: 'bad' }, true).project, 'overview')
})

test('only the relevant role and lifecycle stage expose each footer action', () => {
  const actions = (tab, role, state, delivered = false, enabled = true) =>
    milestoneActions(tab, role, { state, deliveryHash: delivered ? '0xabc' : ZeroHash }, enabled)
  assert.deepEqual(actions('terms', 'client', states.open), ['fund'])
  assert.deepEqual(actions('terms', 'freelancer', states.open), [])
  assert.deepEqual(actions('delivery', 'freelancer', states.funded), ['delivery'])
  assert.deepEqual(actions('delivery', 'client', states.submitted, true), ['rework', 'approval'])
  assert.deepEqual(actions('changes', 'freelancer', states.funded), ['change_order'])
  assert.deepEqual(actions('changes', 'client', states.funded, true), [])
  assert.deepEqual(actions('disputes', 'client', states.funded, true), ['evidence'])
  assert.deepEqual(actions('disputes', 'arbitrator', states.disputed, true), ['ruling'])
  assert.deepEqual(actions('disputes', 'freelancer', states.disputed, true), ['evidence'])
  for (const tab of ['terms', 'delivery', 'changes', 'disputes']) {
    for (const state of Object.values(states)) {
      assert.deepEqual(actions(tab, 'viewer', state), [])
      assert.deepEqual(actions(tab, 'client', state, false, false), [])
    }
    for (const role of ['client', 'freelancer', 'arbitrator'])
      assert.deepEqual(actions(tab, role, states.settled, true), [])
  }
})
test('Sepolia explorer links use transaction, address and contract destinations', () => {
  const base = 'https://sepolia.etherscan.io'
  const hash = '0x' + 'a'.repeat(64)
  const wallet = '0x' + 'b'.repeat(40)
  assert.equal(explorerUrl(hash), base + '/tx/' + hash)
  assert.equal(explorerUrl(wallet, true), base + '/address/' + wallet)
  assert.equal(explorerUrl(wallet, true, true), base + '/address/' + wallet + '#readContract')
})
