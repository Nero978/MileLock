import { ZeroHash } from 'ethers'
import { states } from '@/contracts/milelock.js'

export function milestoneActions(tab, role, milestone, enabled) {
  if (!enabled) return []
  const state = Number(milestone.state)
  const client = role === 'client'
  const participant = client || role === 'freelancer'
  const delivered = milestone.deliveryHash !== ZeroHash
  if (tab === 'terms' && client && state === states.open) return ['fund']
  if (
    tab === 'changes' &&
    participant &&
    !delivered &&
    [states.open, states.funded].includes(state)
  )
    return ['change_order']
  if (tab === 'delivery') {
    if (client && state === states.submitted) return ['rework', 'approval']
    if (role === 'freelancer' && state === states.funded) return ['delivery']
  }
  if (tab === 'disputes') {
    if (state === states.disputed && role === 'arbitrator') return ['ruling']
    if (
      participant &&
      (state === states.disputed ||
        (delivered && [states.submitted, states.funded].includes(state)))
    )
      return ['evidence']
  }
  return []
}
