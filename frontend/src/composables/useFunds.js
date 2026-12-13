import { ref, shallowRef, watch, onScopeDispose } from 'vue'

export function useFunds(scope, fetchData) {
  const summary = shallowRef(null)
  const rows = shallowRef([])
  const state = ref('idle')
  const through = ref(null)
  const next = ref(null)
  const loading = ref(false)
  const failed = ref(false)
  let version = 0
  let timer
  function clear() {
    ++version
    clearTimeout(timer)
    rows.value = []
    next.value = null
    through.value = null
    summary.value = null
    state.value = 'idle'
    loading.value = false
    failed.value = false
  }
  async function load(before = null, poll = 0) {
    const current = scope.value
    if (!current) return
    const id = ++version
    clearTimeout(timer)
    loading.value = !poll
    failed.value = false
    try {
      const { account, registry, view, filters } = current
      const [totals, page] = await Promise.all([
        before ? summary.value : fetchData('summary', { registry, refresh: !poll }),
        fetchData(view, { registry, refresh: false, ...filters, before }),
      ])
      if (id !== version) return
      if ([totals, page].some((data) => data.account.toLowerCase() !== account.toLowerCase()))
        throw new Error('Account mismatch')
      summary.value = totals
      rows.value = before ? [...rows.value, ...page.items] : page.items
      next.value = page.next_cursor
      through.value = page.indexed_through
      state.value = totals.sync_state
      if (!before && state.value === 'running') {
        if (poll >= 24) state.value = 'delayed'
        else timer = setTimeout(() => load(null, poll + 1), Math.min(6000, 2000 + poll * 1000))
      }
    } catch {
      if (id === version) failed.value = true
    } finally {
      if (id === version) loading.value = false
    }
  }
  watch(
    scope,
    () => {
      clear()
      void load()
    },
    { immediate: true },
  )
  onScopeDispose(clear)
  return { summary, rows, state, through, next, loading, failed, load }
}
