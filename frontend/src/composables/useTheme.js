import { readonly, ref } from 'vue'

const settings = ['auto', 'light', 'dark']
const setting = ref('auto')
const theme = ref('light')
let media
let initialized = false

function applyTheme() {
  theme.value = setting.value === 'auto' ? (media.matches ? 'dark' : 'light') : setting.value
  const root = document.documentElement
  if (theme.value === 'dark') root.setAttribute('theme-mode', 'dark')
  else root.removeAttribute('theme-mode')
  root.style.colorScheme = theme.value
}

export function initializeTheme() {
  if (initialized) return
  initialized = true
  media = window.matchMedia('(prefers-color-scheme: dark)')
  try {
    const saved = localStorage.getItem('milelock-theme')
    if (settings.includes(saved)) setting.value = saved
  } catch {
    /* Storage may be unavailable. */
  }
  applyTheme()
  media.addEventListener('change', applyTheme)
  window.addEventListener('storage', (event) => {
    if (event.key !== 'milelock-theme' && event.key !== null) return
    setting.value = settings.includes(event.newValue) ? event.newValue : 'auto'
    applyTheme()
  })
}

export function useTheme() {
  initializeTheme()
  function setTheme(value) {
    if (!settings.includes(value)) return
    setting.value = value
    try {
      localStorage.setItem('milelock-theme', value)
    } catch {
      /* Keep the current selection. */
    }
    applyTheme()
  }
  return { setting: readonly(setting), theme: readonly(theme), setTheme }
}
