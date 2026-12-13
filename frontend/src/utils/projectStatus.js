export function projectStatus({ accepted, milestoneCount }) {
  if (accepted) return 'work.accepted'
  return milestoneCount > 0n ? 'work.awaitingAcceptance' : 'work.awaitingMilestones'
}
