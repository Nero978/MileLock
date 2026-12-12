import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readProjectPage, readRecentTasks, states } from '../src/contracts/milelock.js'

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
    project(3n, 'client', true),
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
    await readRecentTasks({ registry, escrow }, projects, wallet.toLowerCase(), 10),
    [
      { projectId: 1n, action: 'accept' },
      { projectId: 4n, milestoneId: 3n, action: 'rule' },
      { projectId: 3n, milestoneId: 2n, action: 'fund' },
    ],
  )
})
