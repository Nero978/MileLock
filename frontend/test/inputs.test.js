import assert from 'node:assert/strict'
import { parseEther } from 'ethers'
import { test } from 'node:test'
import { amountAndDeadline, WorkspaceInputError } from '@/utils/inputs.js'

test('converts a TDesign DatePicker Date value into milestone terms', () => {
  const dueAt = new Date(Date.now() + 60_000)
  const terms = amountAndDeadline({ amount: '1.25', dueAt, scope: 'Approved scope' })

  assert.deepEqual(terms, [parseEther('1.25'), BigInt(Math.floor(dueAt.getTime() / 1000))])
})

test('rejects invalid DatePicker values', () => {
  assert.throws(
    () => amountAndDeadline({ amount: '1', dueAt: new Date(Number.NaN), scope: 'Approved scope' }),
    WorkspaceInputError,
  )
})
