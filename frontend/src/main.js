import { createPinia } from 'pinia'
import { createApp, watch } from 'vue'
import 'tdesign-vue-next/es/style/index.css'
import App from './App.vue'
import { createAppI18n, localeStorageKey, resolveLocale } from '@/i18n/index.js'
import { router } from '@/router/index.js'
import { useThemeStore } from '@/stores/theme.js'
import '@/styles/theme.css'
import '@/styles/common.css'

const pinia = createPinia()
useThemeStore(pinia).initialize()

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

function updateTitle() {
  const key = router.currentRoute.value.meta.titleKey
  document.title = key ? `${i18n.global.t(key)} - MileLock` : 'MileLock'
}
router.afterEach(updateTitle)
watch(i18n.global.locale, updateTitle)

createApp(App).use(pinia).use(i18n).use(router).mount('#app')
