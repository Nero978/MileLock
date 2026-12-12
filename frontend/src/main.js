import { createApp, watch } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import 'tdesign-vue-next/es/style/index.css'
import App from './App.vue'
import HomeView from './HomeView.vue'
import { createAppI18n, localeStorageKey, resolveLocale } from './i18n.js'
import StatusView from './StatusView.vue'
import './style.css'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: HomeView },
    { path: '/status', component: StatusView },
    { path: '/projects', component: () => import('./workspace/ProjectWorkspace.vue') },
  ],
})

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
