import assert from 'node:assert/strict'
import { test } from 'node:test'
import { parseEther } from 'ethers'
import { prepareTerms, resolveTerms } from '@/utils/terms.js'
import { contentHash } from '@/utils/contentHash.js'
import { readProject } from '@/contracts/milelock.js'

const original = {
  name: 'Launch',
  scope: 'Homepage',
  acceptance: 'Pass review',
  links: 'https://example.org/a',
}
const update = {
  reason: 'New locale',
  scope: 'Two languages',
  acceptance: 'Both reviewed',
  links: 'ipfs://ref',
}
function binding(id, fields, amount) {
  const kind = id ? 'change_order' : 'milestone_terms'
  return {
    milestone_id: '7',
    proposal_id: String(id),
    base_version: id ? '1' : '0',
    amount: String(amount),
    due_at: '1890000000',
    content: {
      status: 'confirmed',
      kind,
      payload: fields,
      content_hash: contentHash(kind, fields),
    },
  }
}
const bindings = [binding(0, original, 100), binding(9, update, 150)]
const proposal = {
  id: 9n,
  baseVersion: 1n,
  scopeHash: bindings[1].content.content_hash,
  amount: 150n,
  dueAt: 1890000000n,
  applied: false,
  clientApproved: true,
  freelancerApproved: true,
}
const milestone = {
  id: 7n,
  amount: 100n,
  dueAt: 1890000000n,
  version: 1n,
  scopeHash: bindings[0].content.content_hash,
  proposals: [proposal],
}

test('submits the full canonical payload hash for both entry points', () => {
  const form = { ...original, amount: '1.01', dueAt: new Date(Date.now() + 60000) }
  const initial = prepareTerms(form)
  assert.equal(initial.args[2], contentHash('milestone_terms', original))
  assert.equal(initial.args[0], parseEther('1.01'))
  const change = prepareTerms({ ...form, ...update }, milestone)
  assert.deepEqual(change.fields, update)
  assert.equal(change.args[2], contentHash('change_order', update))
  assert.throws(() => prepareTerms({ ...form, acceptance: ' ' }))
  assert.throws(() => prepareTerms(form, milestone))
  assert.throws(() =>
    prepareTerms({ ...form, ...update, amount: '0.000000000000000001' }, milestone),
  )
})
test('both approvals without application preserve old terms and amount', () => {
  const data = resolveTerms(milestone, bindings)
  assert.equal(data.current.amount, 100n)
  assert.deepEqual(data.current.fields, original)
  assert.deepEqual(data.proposals.get(9n).fields, update)
  assert.equal(data.history.length, 0)
})
test('only applied changes advance history and retain the milestone name', () => {
  const live = {
    ...milestone,
    version: 2n,
    scopeHash: proposal.scopeHash,
    amount: 150n,
    proposals: [{ ...proposal, applied: true }],
  }
  const data = resolveTerms(live, bindings)
  assert.deepEqual(data.current.fields, update)
  assert.equal(data.name, original.name)
  assert.equal(data.history.length, 1)
  assert.equal(data.versions.get(1n).amount, 100n)
  assert.deepEqual(data.history[0].fields, original)
  assert.equal(resolveTerms({ ...live, amount: 149n }, bindings).current.status, 'mismatch')
})
test('legacy hashes remain visible and unverified text is withheld', () => {
  const legacy = resolveTerms(milestone, [])
  assert.equal(legacy.current.status, 'missing')
  assert.equal(legacy.current.scopeHash, milestone.scopeHash)
  const altered = structuredClone(bindings)
  altered[0].content.payload.scope = 'changed'
  altered[1].base_version = '2'
  const data = resolveTerms(milestone, altered)
  assert.equal(data.current.status, 'mismatch')
  assert.equal(data.current.fields, undefined)
  assert.equal(data.proposals.get(9n).fields, undefined)
})
test('older proposals are not lost behind 32 unrelated entries', async () => {
  const obj = (value) => ({ toObject: () => value })
  const registry = {
    projectCount: async () => 1n,
    milestoneCount: async () => 1n,
    getProject: async () => obj({ milestoneCount: 1n }),
    getTerms: async () => obj({ projectId: 1n }),
  }
  const changes = {
    proposalCount: async () => 40n,
    proposals: async (id, { blockTag }) => {
      assert.equal(blockTag, 10)
      return obj({ milestoneId: id === 1n ? 1n : 2n })
    },
  }
  const project = await readProject(
    { registry, changes, escrow: { escrows: async () => obj({}) } },
    1n,
    10,
  )
  assert.deepEqual(
    project.milestones[0].proposals.map((x) => x.id),
    [1n],
  )
})
