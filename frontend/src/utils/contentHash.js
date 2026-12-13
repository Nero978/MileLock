import { AbiCoder, keccak256 } from 'ethers'

/** Keep in sync with backend/app/utils/content_hash.py */
export const CONTENT_KINDS = {
  milestone_terms: ['name', 'scope', 'acceptance', 'links'],
  rework: ['summary', 'deliveryHash'],
  approval: ['deliveryHash'],
  ruling: ['summary', 'share'],
  delivery: ['summary', 'links', 'notes'],
  change_order: ['reason', 'scope', 'acceptance', 'links'],
  evidence: ['summary', 'links', 'notes'],
}

export function normalizeField(value) {
  if (value == null) return ''
  return String(value).normalize('NFC').trim()
}

export function canonicalValues(kind, payload = {}) {
  const fields = CONTENT_KINDS[kind]
  if (!fields) throw new Error(`Unsupported content kind: ${kind}`)
  const values = [kind, ...fields.map((name) => normalizeField(payload[name]))]
  const submissionId = kind === 'delivery' ? normalizeField(payload.submissionId) : ''
  if (submissionId) values.push(submissionId)
  return values
}

export function contentHash(kind, payload = {}) {
  const values = canonicalValues(kind, payload)
  if (!values.slice(1, CONTENT_KINDS[kind].length + 1).some(Boolean))
    throw new Error('Content payload is empty')
  const types = values.map(() => 'string')
  return keccak256(AbiCoder.defaultAbiCoder().encode(types, values))
}
