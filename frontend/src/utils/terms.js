import { contentHash, CONTENT_KINDS, normalizeField } from './contentHash.js'
import { WorkspaceInputError, amountAndDeadline } from './inputs.js'

export function emptyTerms() {
  return { name: '', reason: '', scope: '', acceptance: '', links: '', amount: '', dueAt: '' }
}

// Snapshot the fields before any wallet or API prompts.
export function prepareTerms(form, milestone) {
  const kind = milestone ? 'change_order' : 'milestone_terms'
  const fields = Object.fromEntries(
    CONTENT_KINDS[kind].map((key) => [key, normalizeField(form[key])]),
  )
  if (Object.entries(fields).some(([key, value]) => key !== 'links' && !value))
    throw new WorkspaceInputError('work.errors.text')
  const [amount, dueAt] = amountAndDeadline(form, milestone?.amount)
  return { kind, fields, args: [amount, dueAt, contentHash(kind, fields)] }
}

function verified(binding, record, kind) {
  if (!binding) return { status: 'missing' }
  const content = binding.content
  try {
    if (
      content.status === 'confirmed' &&
      content.kind === kind &&
      content.content_hash === record.scopeHash &&
      contentHash(kind, content.payload) === record.scopeHash &&
      binding.amount === String(record.amount) &&
      binding.due_at === String(record.dueAt) &&
      binding.base_version === String(record.baseVersion ?? 0)
    ) {
      return { status: 'verified', fields: content.payload }
    }
  } catch {
    /* Malformed original data must not prevent access to on-chain terms. */
  }
  return { status: 'mismatch' }
}

// Draft sequence numbers never determine which version is effective.
export function resolveTerms(milestone, bindings) {
  const byProposal = new Map(
    bindings.filter((b) => b.milestone_id === String(milestone.id)).map((b) => [b.proposal_id, b]),
  )
  const initial = byProposal.get('0')
  const versions = new Map()
  const proposals = new Map()
  if (initial) {
    const original = {
      amount: BigInt(initial.amount),
      dueAt: BigInt(initial.due_at),
      scopeHash: initial.content.content_hash,
      version: 1n,
    }
    versions.set(1n, { ...original, ...verified(initial, original, 'milestone_terms') })
  }
  for (const proposal of milestone.proposals) {
    const version = proposal.baseVersion + 1n
    const record = {
      ...proposal,
      version,
      ...verified(byProposal.get(String(proposal.id)), proposal, 'change_order'),
    }
    proposals.set(proposal.id, record)
    if (proposal.applied && version <= milestone.version) versions.set(version, record)
  }
  const live = versions.get(milestone.version)
  const matches =
    live &&
    live.scopeHash === milestone.scopeHash &&
    live.amount === milestone.amount &&
    live.dueAt === milestone.dueAt
  const current = {
    ...milestone,
    status: matches ? live.status : live ? 'mismatch' : 'missing',
    fields: matches ? live.fields : undefined,
  }
  versions.set(milestone.version, current)
  const history = [...versions.values()]
    .filter((row) => row.version < milestone.version)
    .sort((a, b) => (a.version > b.version ? -1 : 1))
  return { current, history, versions, proposals, name: versions.get(1n)?.fields?.name }
}
