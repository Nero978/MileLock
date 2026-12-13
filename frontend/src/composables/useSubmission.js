import { computed, ref } from 'vue'

// Acquire synchronously, before Vue patches the button or another Enter event fires.
export function useSubmission() {
  const active = ref(null)
  const busy = computed(() => active.value !== null)
  async function run(action, task) {
    if (busy.value) return
    active.value = action
    try {
      return await task()
    } finally {
      active.value = null
    }
  }
  return { active, busy, run }
}

export function dialogLock(busy) {
  return busy
    ? {
        closeBtn: false,
        closeOnOverlayClick: false,
        closeOnEscKeydown: false,
        cancelBtn: null,
      }
    : {}
}
