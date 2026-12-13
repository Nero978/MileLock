import { states } from '@/contracts/milelock.js'

export const statusThemes = {
  pending: 'warning',
  in_progress: 'primary',
  disputed: 'danger',
  completed: 'success',
}

export function projectStatus({ accepted, milestoneCount, milestones = [] }) {
  if (!accepted) return 'pending'
  if (milestones.some(({ state }) => Number(state) === states.disputed)) return 'disputed'
  if (
    milestones.length &&
    BigInt(milestones.length) === BigInt(milestoneCount) &&
    milestones.every(({ state }) => Number(state) === states.settled)
  )
    return 'completed'
  return 'in_progress'
}
