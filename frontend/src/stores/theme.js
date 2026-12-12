import { defineStore } from 'pinia'
import { onScopeDispose, ref } from 'vue'

const settings = ['auto', 'light', 'dark']
const storageKey = 'milelock-theme'

export const useThemeStore = defineStore('theme', () => {
  const setting = ref('auto')
  const theme = ref('light')
  let media

  function applyTheme() {
    theme.value = setting.value === 'auto' ? (media.matches ? 'dark' : 'light') : setting.value
    const root = document.documentElement
    if (theme.value === 'dark') root.setAttribute('theme-mode', 'dark')
    else root.removeAttribute('theme-mode')
    root.style.colorScheme = theme.value
  }

  function syncTheme(event) {
    if (event.key !== storageKey && event.key !== null) return
    setting.value = settings.includes(event.newValue) ? event.newValue : 'auto'
    applyTheme()
  }

  function initialize() {
    if (media) return
    media = window.matchMedia('(prefers-color-scheme: dark)')
    try {
      const saved = window.localStorage.getItem(storageKey)
      if (settings.includes(saved)) setting.value = saved
    } catch {
      // Storage may be unavailable.
    }
    applyTheme()
    media.addEventListener('change', applyTheme)
    window.addEventListener('storage', syncTheme)
  }

  function setTheme(value) {
    if (!settings.includes(value)) return
    initialize()
    setting.value = value
    try {
      window.localStorage.setItem(storageKey, value)
    } catch {
      // Keep the current selection for this tab.
    }
    applyTheme()
  }

  onScopeDispose(() => {
    media?.removeEventListener('change', applyTheme)
    window.removeEventListener('storage', syncTheme)
  })

  return { setting, theme, initialize, setTheme }
})
