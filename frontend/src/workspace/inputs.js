import { ZeroAddress, getAddress, id, isAddress, parseEther } from 'ethers'

export class WorkspaceInputError extends Error {}

export function projectParticipants(client, freelancer, arbitrator) {
  const addresses = [client, freelancer.trim(), arbitrator.trim()]
  if (!addresses.every(isAddress)) throw new WorkspaceInputError('work.errors.address')
  const normalized = addresses.map(getAddress)
  if (normalized.includes(ZeroAddress) || new Set(normalized).size !== 3) {
    throw new WorkspaceInputError('work.errors.participants')
  }
  return normalized.slice(1)
}

export function toAmount(text, min = 1n, max = 2n ** 256n - 1n) {
  let amount
  try {
    const value = text.trim()
    if (!/^\d+(?:\.\d{1,18})?$/.test(value)) throw new Error('Invalid decimal amount')
    amount = parseEther(value)
  } catch {
    throw new WorkspaceInputError('work.errors.amount')
  }
  if (amount < min || amount > max) throw new WorkspaceInputError('work.errors.amount')
  return amount
}

export function toHash(text) {
  const value = text.trim()
  if (!value) throw new WorkspaceInputError('work.errors.text')
  return id(value)
}

export function milestoneTerms(form, min = 1n) {
  const timestamp = Math.floor(Date.parse(form.dueAt) / 1000)
  if (!Number.isFinite(timestamp) || timestamp <= Math.floor(Date.now() / 1000)) {
    throw new WorkspaceInputError('work.errors.deadline')
  }
  return [toAmount(form.amount, min), BigInt(timestamp), toHash(form.scope)]
}

export function formatLocalInput(timestamp) {
  const date = new Date(Number(timestamp) * 1000)
  const pad = (number) => String(number).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}
