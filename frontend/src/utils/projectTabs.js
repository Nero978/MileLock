const sections = ['delivery', 'changes', 'disputes']
const projectSections = ['milestones', 'timeline']

const base = 'projects/:id([1-9][0-9]*)'
export const projectRoute = {
  path: base + '/:projectTab(' + projectSections.join('|') + ')?',
  name: 'project-detail',
}
export const milestoneRoute = {
  path: base + '/milestones/:milestone([1-9][0-9]*)/:section(' + sections.join('|') + ')?',
  name: 'milestone-detail',
}

export function projectTabs(route, participant, historyState) {
  const drawer = Boolean(route.params.milestone)
  const timeline = drawer ? historyState?.returnToTimeline : route.params.projectTab === 'timeline'
  return {
    project:
      timeline && participant
        ? 'timeline'
        : drawer || route.params.projectTab === 'milestones'
          ? 'milestones'
          : 'overview',
    milestone: route.params.section || 'terms',
  }
}

// A shared link identifies the content. Only this history entry remembers
// which project tab was underneath the drawer.
export function projectLocation(id, project = 'overview', milestone, section, query = {}) {
  const params = { id: String(id) }
  const next = { ...query }
  delete next.tab
  delete next.milestone
  delete next.fromTab
  if (milestone) {
    params.milestone = String(milestone)
    params.section = sections.includes(section) ? section : null
  } else params.projectTab = projectSections.includes(project) ? project : null
  return {
    name: milestone ? milestoneRoute.name : projectRoute.name,
    params,
    query: next,
    state: { returnToTimeline: Boolean(milestone && project === 'timeline') },
  }
}

export function normalizeProjectLink(to) {
  if (to.name !== projectRoute.name && to.name !== milestoneRoute.name) return true
  const { tab, milestone, fromTab } = to.query
  const drawer = to.params.milestone
  if (milestone === undefined && fromTab === undefined && tab === undefined) return true
  const legacyId =
    typeof milestone === 'string' && /^[1-9][0-9]*$/.test(milestone) ? milestone : undefined
  const parent =
    (drawer || legacyId) && fromTab === 'timeline' ? 'timeline' : to.params.projectTab || tab
  return {
    ...projectLocation(
      to.params.id,
      parent,
      drawer || legacyId,
      to.params.section || tab,
      to.query,
    ),
    hash: to.hash,
    replace: true,
  }
}
