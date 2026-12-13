import test from 'node:test'
import assert from 'node:assert/strict'
import { ZeroHash } from 'ethers'
import { explorerUrl, states } from '@/contracts/milelock.js'
import { createRouter, createMemoryHistory } from 'vue-router'
import { projectTabs, projectLocation, milestoneRoute, projectRoute } from '@/utils/projectTabs.js'
import { milestoneActions } from '@/utils/milestoneActions.js'

function createProjectRouter() {
  const history = createMemoryHistory()
  return createRouter({
    history,
    routes: [
      { ...projectRoute, path: '/' + projectRoute.path, component: {} },
      { ...milestoneRoute, path: '/' + milestoneRoute.path, component: {} },
    ],
  })
}

test('drawer navigation preserves the timeline and unrelated filters', async () => {
  const router = createProjectRouter()
  await router.push(projectLocation(7, 'timeline', 13))
  const current = () => router.currentRoute.value
  assert.equal(current().fullPath, '/projects/7/milestones/13')
  const tabs = () => projectTabs(current(), true, router.options.history.state)
  assert.deepEqual(tabs(), { project: 'timeline', milestone: 'terms' })
  for (const section of ['delivery', 'changes', 'disputes', 'terms']) {
    await router.replace(projectLocation(7, tabs().project, 13, section, { filter: 'mine' }))
    assert.equal(
      current().fullPath,
      '/projects/7/milestones/13' + (section === 'terms' ? '' : '/' + section) + '?filter=mine',
    )
    assert.deepEqual(tabs(), { project: 'timeline', milestone: section })
  }
  await router.replace(projectLocation(7, tabs().project, null, null, current().query))
  assert.equal(current().fullPath, '/projects/7/timeline?filter=mine')
  assert.equal(projectTabs(current(), false).project, 'overview')
})

test('query parameters do not select a tab or open the drawer', async () => {
  const router = createProjectRouter()
  const path = '/projects/7?tab=delivery&milestone=13&fromTab=timeline'
  await router.push(path)
  assert.equal(router.currentRoute.value.fullPath, path)
  assert.deepEqual(projectTabs(router.currentRoute.value, true), {
    project: 'overview',
    milestone: 'terms',
  })
})

test('all seven canonical paths round-trip without navigation parameters', async () => {
  const router = createProjectRouter()
  for (const parent of ['milestones', 'timeline', 'overview']) {
    await router.replace(projectLocation(7, parent))
    assert.equal(
      router.currentRoute.value.fullPath,
      '/projects/7' + (parent === 'overview' ? '' : '/' + parent),
    )
    assert.equal(projectTabs(router.currentRoute.value, true).project, parent)
  }
  for (const section of ['delivery', 'changes', 'disputes', 'terms']) {
    const path = '/projects/7/milestones/13' + (section === 'terms' ? '' : '/' + section)
    assert.equal(router.resolve(projectLocation(7, 'timeline', 13, section)).href, path)
    await router.push(path)
    assert.deepEqual(projectTabs(router.currentRoute.value, true, router.options.history.state), {
      project: 'milestones',
      milestone: section,
    })
  }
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
