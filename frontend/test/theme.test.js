import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createPinia, storeToRefs } from 'pinia'
import { useThemeStore } from '../src/stores/theme.js'

function browser(t, { saved = null, dark = false, blocked = false } = {}) {
  const listeners = {}
  const attrs = new Map()
  const storage = new Map(saved ? [['milelock-theme', saved]] : [])
  const media = {
    matches: dark,
    addEventListener: (_, listener) => {
      listeners.system = listener
    },
  }
  const fixtures = {
    window: {
      matchMedia: () => media,
      addEventListener: (_, listener) => {
        listeners.storage = listener
      },
    },
    document: {
      documentElement: {
        setAttribute: (key, value) => attrs.set(key, value),
        removeAttribute: (key) => attrs.delete(key),
        style: {},
      },
    },
    localStorage: {
      getItem: (key) => {
        if (blocked) throw new Error('Storage blocked')
        return storage.get(key)
      },
      setItem: (key, value) => {
        if (blocked) throw new Error('Storage blocked')
        storage.set(key, value)
      },
    },
  }
  fixtures.window.localStorage = fixtures.localStorage
  for (const [key, value] of Object.entries(fixtures)) {
    const descriptor = Object.getOwnPropertyDescriptor(globalThis, key)
    Object.defineProperty(globalThis, key, { value, configurable: true, writable: true })
    t.after(() => {
      if (descriptor) Object.defineProperty(globalThis, key, descriptor)
      else Reflect.deleteProperty(globalThis, key)
    })
  }
  return { listeners, media, attrs, storage }
}

test('persists explicit appearance, follows system changes and syncs other tabs', (t) => {
  const env = browser(t, { saved: 'dark' })
  const store = useThemeStore(createPinia())
  store.initialize()
  const { setting, theme } = storeToRefs(store)
  const { setTheme } = store
  assert.equal(theme.value, 'dark')
  assert.equal(env.attrs.get('theme-mode'), 'dark')
  setTheme('light')
  assert.equal(env.storage.get('milelock-theme'), 'light')
  assert.equal(env.attrs.has('theme-mode'), false)
  env.media.matches = true
  env.listeners.system()
  assert.equal(theme.value, 'light')
  setTheme('auto')
  assert.equal(theme.value, 'dark')
  env.media.matches = false
  env.listeners.system()
  assert.equal(theme.value, 'light')
  env.listeners.storage({ key: 'milelock-theme', newValue: 'dark' })
  assert.equal(setting.value, 'dark')
  assert.equal(theme.value, 'dark')
  setTheme('invalid')
  assert.equal(setting.value, 'dark')
})

test('appearance still works when browser storage is blocked', (t) => {
  browser(t, { blocked: true, dark: true })
  const store = useThemeStore(createPinia())
  store.initialize()
  const { setting, theme } = storeToRefs(store)
  const { setTheme } = store
  assert.equal(setting.value, 'auto')
  assert.equal(theme.value, 'dark')
  assert.doesNotThrow(() => setTheme('light'))
  assert.equal(theme.value, 'light')
})
