const sections = ['terms', 'delivery', 'changes', 'disputes']
export function projectTabs(query, participant) {
  const timeline = query.tab === 'timeline' || (query.milestone && query.fromTab === 'timeline')
  return {
    project:
      timeline && participant
        ? 'timeline'
        : query.milestone || query.tab === 'milestones'
          ? 'milestones'
          : 'overview',
    milestone: query.milestone && sections.includes(query.tab) ? query.tab : 'terms',
  }
}
export function tabQuery(query, project, milestone, section = 'terms') {
  return {
    ...query,
    tab: milestone ? section : project,
    milestone: milestone ? String(milestone) : undefined,
    fromTab: milestone && project === 'timeline' ? 'timeline' : undefined,
  }
}
