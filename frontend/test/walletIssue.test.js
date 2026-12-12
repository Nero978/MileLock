import assert from 'node:assert/strict'
import { test } from 'node:test'
import { getWalletIssue } from '../src/composables/walletIssue.js'

test('prompts only after wallet detection and resolves prerequisites in order', () => {
  const disconnected = { ready: true, account: '', onSepolia: false, matchesSession: false }
  assert.equal(getWalletIssue({ ...disconnected, ready: false }), null)
  assert.equal(getWalletIssue(disconnected), 'connect')
  const connected = { ...disconnected, account: '0x123' }
  assert.equal(getWalletIssue(connected), 'network')
  const onSepolia = { ...connected, onSepolia: true }
  assert.equal(getWalletIssue(onSepolia), 'account')
  assert.equal(getWalletIssue({ ...onSepolia, matchesSession: true }), null)
})
