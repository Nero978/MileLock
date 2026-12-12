import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createPinia, disposePinia } from 'pinia'
import { useSidebarStore } from '../src/stores/sidebar.js'

function setup(t, { mobile = false, saved = null, blocked = false } = {}) {
  const descriptor = Object.getOwnPropertyDescriptor(globalThis, 'window')
  const storage = new Map(saved === null ? [] : [['milelock-sidebar-collapsed', saved]])
  let onChange
  let removed = false
  const media = {
    matches: mobile,
    addEventListener: (_, listener) => {
      onChange = listener
    },
    removeEventListener: (_, listener) => {
      removed = listener === onChange
    },
  }
  Object.defineProperty(globalThis, 'window', {
    configurable: true,
    value: {
      matchMedia: () => media,
      localStorage: {
        getItem: (key) => {
          if (blocked) throw new Error('Blocked')
          return storage.get(key)
        },
        setItem: (key, value) => {
          if (blocked) throw new Error('Blocked')
          storage.set(key, value)
        },
      },
    },
  })
  const pinia = createPinia()
  const store = useSidebarStore(pinia)
  store.initialize()
  t.after(() => {
    disposePinia(pinia)
    if (descriptor) Object.defineProperty(globalThis, 'window', descriptor)
    else Reflect.deleteProperty(globalThis, 'window')
  })
  return {
    store,
    storage,
    resize(mobile) {
      media.matches = mobile
      onChange()
    },
    dispose() {
      disposePinia(pinia)
      assert.equal(removed, true)
    },
  }
}

test('desktop sidebar restores and saves its collapsed preference', (t) => {
  const { store, storage, dispose } = setup(t, { saved: 'true' })
  assert.equal(store.collapsed, true)
  store.toggle()
  assert.equal(store.collapsed, false)
  assert.equal(storage.get('milelock-sidebar-collapsed'), 'false')
  dispose()
})

test('mobile drawer starts closed and does not overwrite the desktop preference', (t) => {
  const { store, resize, storage } = setup(t, { mobile: true, saved: 'true' })
  assert.equal(store.mobileOpen, false)
  store.toggle()
  assert.equal(store.mobileOpen, true)
  assert.equal(storage.get('milelock-sidebar-collapsed'), 'true')
  store.closeMobile()
  assert.equal(store.mobileOpen, false)
  store.toggle()
  resize(false)
  assert.equal(store.mobileOpen, false)
  assert.equal(store.collapsed, true)
  resize(true)
  assert.equal(store.mobileOpen, false)
})

test('sidebar still opens and closes when storage is unavailable', (t) => {
  const { store } = setup(t, { blocked: true })
  assert.equal(store.collapsed, false)
  assert.doesNotThrow(() => store.toggle())
  assert.equal(store.collapsed, true)
  store.toggle()
  assert.equal(store.collapsed, false)
})
