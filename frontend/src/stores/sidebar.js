import { defineStore } from 'pinia'
import { onScopeDispose, ref } from 'vue'

const storageKey = 'milelock-sidebar-collapsed'

export const useSidebarStore = defineStore('sidebar', () => {
  const collapsed = ref(false)
  const isMobile = ref(false)
  const mobileOpen = ref(false)
  let media

  function closeMobile() {
    mobileOpen.value = false
  }

  function updateViewport() {
    isMobile.value = media.matches
    closeMobile()
  }

  function initialize() {
    if (media) return
    try {
      collapsed.value = window.localStorage.getItem(storageKey) === 'true'
    } catch {
      // Navigation remains available when storage is blocked.
    }
    media = window.matchMedia('(max-width: 760px)')
    updateViewport()
    media.addEventListener('change', updateViewport)
  }

  function toggle() {
    if (isMobile.value) {
      mobileOpen.value = !mobileOpen.value
      return
    }
    collapsed.value = !collapsed.value
    try {
      window.localStorage.setItem(storageKey, String(collapsed.value))
    } catch {
      // Keep the desktop preference for the current tab.
    }
  }

  onScopeDispose(() => media?.removeEventListener('change', updateViewport))

  return { collapsed, isMobile, mobileOpen, initialize, toggle, closeMobile }
})
