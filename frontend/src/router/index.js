import { projectRoute, milestoneRoute, normalizeProjectLink } from '@/utils/projectTabs.js'
import { createRouter, createWebHistory } from 'vue-router'
import { createAuthGuard } from './guards.js'
import { getAuthSession } from '@/composables/useDapp.js'

const workspace = () => import('@/views/projects/ProjectWorkspaceView.vue')
export const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      component: () => import('@/layouts/WebLayout.vue'),
      children: [
        {
          path: '',
          name: 'home',
          component: () => import('@/views/HomeView.vue'),
          meta: { titleKey: 'ui.home' },
        },
        {
          path: 'login',
          name: 'login',
          component: () => import('@/views/LoginView.vue'),
          meta: { titleKey: 'login.title' },
        },
        {
          path: 'status',
          name: 'status',
          component: () => import('@/views/StatusView.vue'),
          meta: { titleKey: 'status.title' },
        },
        {
          path: ':pathMatch(.*)*',
          name: 'not-found',
          component: () => import('@/views/NotFoundView.vue'),
          meta: { titleKey: 'ui.notFound' },
        },
      ],
    },
    {
      path: '/',
      component: () => import('@/layouts/AppLayout.vue'),
      meta: { requiresAuth: true },
      children: [
        {
          path: 'dashboard',
          name: 'dashboard',
          component: () => import('@/views/DashboardView.vue'),
          meta: { titleKey: 'dashboard.title' },
        },
        {
          path: 'funds',
          name: 'funds',
          component: () => import('@/views/FundsView.vue'),
          meta: { titleKey: 'funds.title' },
        },
        {
          path: 'projects',
          name: 'projects',
          component: () => import('@/views/projects/ProjectListView.vue'),
          meta: { titleKey: 'ui.projects' },
          beforeEnter: (to) =>
            typeof to.query.project === 'string' && /^[1-9][0-9]*$/.test(to.query.project)
              ? { name: 'project-detail', params: { id: to.query.project }, replace: true }
              : true,
        },
        {
          path: 'projects/new',
          name: 'project-new',
          component: workspace,
          meta: { titleKey: 'work.createProject' },
        },
        {
          ...projectRoute,
          component: workspace,
          meta: { titleKey: 'work.title' },
        },
        {
          ...milestoneRoute,
          component: workspace,
          meta: { titleKey: 'work.title' },
        },
        {
          path: 'wallet',
          redirect: { name: 'profile' },
        },
        {
          path: 'profile',
          name: 'profile',
          component: () => import('@/views/ProfileView.vue'),
          meta: { titleKey: 'profile.title' },
        },
      ],
    },
  ],
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition
    if (to.hash)
      return {
        el: to.hash,
        behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches
          ? 'instant'
          : 'smooth',
      }
    if (
      to.params.id &&
      to.params.id === from.params.id &&
      (to.params.milestone || from.params.milestone)
    )
      return false
    return { top: 0 }
  },
})
router.beforeEach(createAuthGuard(getAuthSession))
router.beforeEach(normalizeProjectLink)
