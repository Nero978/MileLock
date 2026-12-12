import assert from 'node:assert/strict'
import { test } from 'node:test'
import { dateFromUnixSeconds, formatUnixSeconds } from '../src/utils/dateTime.js'

test('converts contract timestamps in seconds and formats them in the requested locale', () => {
  const timestamp = 1767225600n
  const expected = new Date('2026-01-01T00:00:00.000Z')

  assert.deepEqual(dateFromUnixSeconds(timestamp), expected)
  assert.equal(formatUnixSeconds(timestamp, 'zh-TW'), expected.toLocaleString('zh-TW'))
})

test('displays the original value when a timestamp exceeds the Date range', () => {
  const timestamp = 2n ** 64n - 1n

  assert.equal(formatUnixSeconds(timestamp, 'en'), String(timestamp))
})
