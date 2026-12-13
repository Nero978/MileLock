import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readProjectPage, readDashboardActivity, states } from '@/contracts/milelock.js'

test('paginates projects without repeating project IDs', async () => {
  const registry = {
    projectCount: async () => 14n,
    getProject: async () => ({ toObject: () => ({}) }),
  }
  const first = await readProjectPage(registry, 10)
  assert.equal(first.projects.length, 12)
  assert.equal(first.projects[0].id, 14n)
  assert.equal(first.projects.at(-1).id, 3n)
  const second = await readProjectPage(registry, 10, first.next)
  assert.deepEqual(
    second.projects.map(({ id }) => id),
    [2n, 1n],
  )
  assert.equal(second.next, null)
})

test('returns only actionable tasks for the wallet and its role', async () => {
  const wallet = '0xA'
  const project = (id, role, accepted, milestoneCount = 1n) => ({
    id,
    client: '0xb',
    freelancer: '0xc',
    arbitrator: '0xd',
    [role]: wallet,
    accepted,
    milestoneCount,
  })
  const projects = [
    project(1n, 'freelancer', false),
    project(2n, 'freelancer', false, 0n),
    project(3n, 'client', true, 2n),
    project(4n, 'arbitrator', true),
    project(5n, 'viewer', true),
  ]
  const registry = {
    milestoneCount: async () => 4n,
    getTerms: async (id) => ({
      toObject: () => ({ projectId: id === 4n ? 5n : id === 3n ? 4n : 3n }),
    }),
  }
  const escrow = {
    escrows: async (id) => ({
      state: id === 3n ? states.disputed : id === 2n ? states.open : states.settled,
    }),
  }
  assert.deepEqual(
    (await readDashboardActivity({ registry, escrow }, projects, wallet.toLowerCase(), 10)).tasks,
    [
      { projectId: 1n, action: 'accept' },
      { projectId: 4n, milestoneId: 3n, action: 'rule' },
      { projectId: 3n, milestoneId: 2n, action: 'fund' },
    ],
  )
})

test('an old dispute affects project status without extending the task window', async () => {
  const { projectStatus } = await import('@/utils/projectStatus.js')
  const project = {
    id: 1n,
    client: '0xb',
    freelancer: '0xc',
    arbitrator: '0xa',
    accepted: true,
    milestoneCount: 2n,
  }
  const registry = {
    milestoneCount: async () => 25n,
    getTerms: async (id, { blockTag }) => {
      assert.equal(blockTag, 42)
      return { toObject: () => ({ projectId: id === 1n || id === 25n ? 1n : 2n }) }
    },
  }
  const escrow = {
    escrows: async (id, { blockTag }) => {
      assert.equal(blockTag, 42)
      return { state: id === 1n ? 3n : 4n }
    },
  }
  const { tasks, recent } = await readDashboardActivity({ registry, escrow }, [project], '0xa', 42)
  assert.deepEqual(tasks, [])
  assert.equal(projectStatus(recent[0]), 'disputed')
})
