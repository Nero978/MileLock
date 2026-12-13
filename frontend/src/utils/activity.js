import { contentHash, normalizeField } from './contentHash.js'
import { WorkspaceInputError, toAmount } from './inputs.js'

// Snapshot both the form and the target before opening the wallet.
export function prepareActivity(kind, form, milestone, open = false) {
  const { id, version, deliveryHash, balance } = milestone
  const summary = normalizeField(form.summary)
  const links = normalizeField(form.links)
  if (kind !== 'approval' && !summary) throw new WorkspaceInputError('work.errors.text')
  let fields, method, args
  let target = 'escrow'
  switch (kind) {
    case 'delivery':
      fields = { summary, links, notes: '' }
      if (form.submissionId) fields.submissionId = form.submissionId
      method = 'submit'
      args = [id, version, contentHash(kind, fields)]
      break
    case 'evidence':
      target = 'disputes'
      fields = { summary, links, notes: '' }
      method = open ? 'openDispute' : 'submitEvidence'
      args = [id, contentHash(kind, fields)]
      break
    case 'rework':
    case 'approval':
      fields = kind === 'approval' ? { deliveryHash } : { summary, deliveryHash }
      method = kind === 'approval' ? 'approve' : 'requestRework'
      args = [id, deliveryHash]
      break
    case 'ruling': {
      const amount = toAmount(form.amount, 0n, balance)
      fields = { summary, share: String(amount) }
      target = 'disputes'
      method = 'rule'
      args = [id, amount]
      break
    }
    default:
      throw new WorkspaceInputError('work.errors.input')
  }
  return { kind, fields, method, target, args, digest: contentHash(kind, fields) }
}

// Confirmation order can differ from mining order. The API sorts by block and
// transaction position, including identical submissions and late retries.
export function activityHistory(rows, deliveryHash) {
  let version = 0
  let current
  const entries = rows.map(({ content, chain_digest, client_share, freelancer_share }) => {
    const { kind, payload, content_hash } = content
    const anchored = kind === 'delivery' || kind === 'evidence'
    let valid = false
    try {
      valid =
        content.status === 'confirmed' &&
        contentHash(kind, payload) === content_hash &&
        (anchored
          ? content_hash === chain_digest
          : kind === 'ruling'
            ? payload.share === freelancer_share
            : payload.deliveryHash === chain_digest)
    } catch {
      /* Never render a mismatched original. */
    }
    if (kind === 'delivery') version++
    const entry = {
      kind,
      version,
      author: content.created_by,
      tx: content.tx_hash,
      digest: chain_digest,
      valid,
      anchored,
      fields: valid ? payload : null,
      client: client_share,
      freelancer: freelancer_share,
    }
    if (kind === 'delivery') current = valid && chain_digest === deliveryHash ? entry : undefined
    return entry
  })
  return { entries, current }
}
