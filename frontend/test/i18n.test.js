import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createAppI18n, localeOptions, resolveLocale } from '../src/i18n/index.js'

test('uses the saved language before browser preferences', () => {
  assert.equal(resolveLocale('zh-TW', ['en-US']), 'zh-TW')
  assert.equal(resolveLocale('unknown', ['ja-JP', 'zh-SG']), 'zh-CN')
})

test('maps browser Chinese preferences to the requested script', () => {
  assert.equal(resolveLocale(null, ['zh-Hant-HK']), 'zh-TW')
  assert.equal(resolveLocale(null, ['zh-HK']), 'zh-TW')
  assert.equal(resolveLocale(null, ['zh-MO']), 'zh-TW')
  assert.equal(resolveLocale(null, ['zh-Hans-HK']), 'zh-CN')
  assert.equal(resolveLocale(null, ['zh']), 'zh-CN')
  assert.equal(resolveLocale(null, ['fr-FR', 'en-GB', 'zh-TW']), 'en')
  assert.equal(resolveLocale(null, ['de-DE']), 'en')
})

test('all three locales provide the same translation keys', () => {
  function keys(messages, prefix = '') {
    return Object.entries(messages).flatMap(([key, value]) => {
      const path = prefix + key
      return typeof value === 'string' ? [path] : keys(value, path + '.')
    })
  }

  const { global } = createAppI18n('en')
  const englishKeys = keys(global.getLocaleMessage('en')).sort()
  for (const { value } of localeOptions) {
    assert.deepEqual(keys(global.getLocaleMessage(value)).sort(), englishKeys, value)
  }
})

test('reuses the selected locale to translate existing messages and interpolate a release', () => {
  const { global } = createAppI18n('en')
  assert.equal(global.t('wallet.connectionFailed'), 'Could not connect to the wallet.')
  global.locale.value = 'zh-CN'
  assert.equal(global.t('wallet.connectionFailed'), '无法连接钱包。')
  global.locale.value = 'zh-TW'
  assert.equal(global.t('wallet.connectionFailed'), '無法連接錢包。')
  assert.equal(global.t('deployment.release', { version: 'v0.1.0' }), '發布版本 v0.1.0')
})
