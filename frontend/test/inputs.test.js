import assert from 'node:assert/strict'
import { id, parseEther } from 'ethers'
import { test } from 'node:test'
import { milestoneTerms, WorkspaceInputError } from '../src/views/projects/inputs.js'

test('converts a TDesign DatePicker Date value into milestone terms', () => {
  const dueAt = new Date(Date.now() + 60_000)
  const terms = milestoneTerms({ amount: '1.25', dueAt, scope: 'Approved scope' })

  assert.deepEqual(terms, [
    parseEther('1.25'),
    BigInt(Math.floor(dueAt.getTime() / 1000)),
    id('Approved scope'),
  ])
})

test('rejects invalid DatePicker values', () => {
  assert.throws(
    () => milestoneTerms({ amount: '1', dueAt: new Date(Number.NaN), scope: 'Approved scope' }),
    WorkspaceInputError,
  )
})
