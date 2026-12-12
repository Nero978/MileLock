import { createApp, watch } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import 'tdesign-vue-next/es/style/index.css'
import App from './App.vue'
import { createAppI18n, localeStorageKey, resolveLocale } from './i18n.js'
import { createAuthGuard } from './routerGuard.js'
import StatusView from './StatusView.vue'
import { getAuthSession } from './workspace/useDapp.js'
import './style.css'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: () => import('./HomeView.vue') },
    { path: '/login', name: 'login', component: () => import('./LoginView.vue') },
    { path: '/status', name: 'status', component: StatusView },
    {
      path: '/projects',
      name: 'projects',
      component: () => import('./workspace/ProjectWorkspace.vue'),
      meta: { requiresAuth: true },
    },
  ],
})
router.beforeEach(createAuthGuard(getAuthSession))

let savedLocale = null
try {
  savedLocale = window.localStorage.getItem(localeStorageKey)
} catch {
  // The application still works when storage is blocked.
}

const i18n = createAppI18n(resolveLocale(savedLocale, navigator.languages ?? [navigator.language]))
document.documentElement.lang = i18n.global.locale.value
watch(i18n.global.locale, (locale) => {
  document.documentElement.lang = locale
  try {
    window.localStorage.setItem(localeStorageKey, locale)
  } catch {
    // The selected language still applies for the current page.
  }
})

createApp(App).use(i18n).use(router).mount('#app')
