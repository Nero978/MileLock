import { onScopeDispose, ref, shallowRef, watch } from 'vue'

const MAX_POLLS = 24

// Only a user-initiated first-page request may enqueue a refresh.
export function useProjectTimeline(props, fetchPage) {
  const entries = shallowRef([])
  const next = ref(null)
  const indexedThrough = ref(null)
  const loading = ref(false)
  const failed = ref(false)
  const syncState = ref('idle')
  const retryIn = ref(0)
  let request = 0
  let timer
  let countdown

  function clear() {
    ++request
    clearTimeout(timer)
    clearInterval(countdown)
    entries.value = []
    next.value = null
    indexedThrough.value = null
    syncState.value = 'idle'
    retryIn.value = 0
    loading.value = false
  }

  async function load(before, poll = 0) {
    const id = ++request
    clearTimeout(timer)
    if (!poll) loading.value = true
    failed.value = false
    try {
      const page = await fetchPage(props.registry, props.projectId, before, !before && !poll)
      if (id !== request) return
      entries.value = before ? [...entries.value, ...page.items] : page.items
      next.value = page.next_cursor
      indexedThrough.value = page.indexed_through
      if (before) return
      syncState.value = page.sync_state
      clearInterval(countdown)
      retryIn.value = page.retry_in || 0
      if (retryIn.value) {
        countdown = setInterval(() => {
          if (--retryIn.value <= 0) clearInterval(countdown)
        }, 1000)
      }
      if (syncState.value === 'running') {
        if (poll >= MAX_POLLS) {
          syncState.value = 'delayed'
          return
        }
        timer = setTimeout(() => load(undefined, poll + 1), Math.min(2000 + poll * 1000, 6000))
      }
    } catch (error) {
      if (id !== request) return
      if ([401, 403].includes(error.response?.status)) clear()
      failed.value = true
      syncState.value = 'idle'
    } finally {
      if (id === request) loading.value = false
    }
  }

  watch(
    [() => props.registry, () => props.projectId],
    () => {
      clear()
      void load()
    },
    { immediate: true },
  )
  onScopeDispose(clear)
  return { entries, next, indexedThrough, loading, failed, syncState, retryIn, load }
}
