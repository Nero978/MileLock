import assert from 'node:assert/strict'
import { test } from 'node:test'
import { canonicalValues, contentHash } from '../src/utils/contentHash.js'

const sample = {
  name: 'Website redesign',
  scope: 'Build landing page',
  acceptance: 'Matches mockups',
  links: 'https://example.com/brief',
}

test('matches the backend ABI content-hash fixture', () => {
  assert.equal(
    contentHash('milestone_terms', sample),
    '0x9c24b8b626af9e497c83c23728bcba0ebc4d063c4e93a06fcaa52a46b7b5a229',
  )
  assert.deepEqual(canonicalValues('milestone_terms', sample), [
    'milestone_terms',
    'Website redesign',
    'Build landing page',
    'Matches mockups',
    'https://example.com/brief',
  ])
})

test('trims fields before hashing', () => {
  const padded = Object.fromEntries(
    Object.entries(sample).map(([key, value]) => [key, `  ${value}  `]),
  )
  assert.equal(contentHash('milestone_terms', padded), contentHash('milestone_terms', sample))
})
