import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createAppI18n } from '@/i18n/index.js'
import { projectStatus, statusThemes } from '@/utils/projectStatus.js'

test('pending, disputed and fully settled projects have distinct status labels', () => {
  const { global } = createAppI18n('zh-CN')
  assert.deepEqual(
    Object.keys(statusThemes).map((key) => global.t('projectStatus.' + key)),
    ['待接受', '进行中', '争议中', '已完成'],
  )
  const status = (accepted, values, count = values.length) =>
    projectStatus({
      accepted,
      milestoneCount: BigInt(count),
      milestones: values.map((state) => ({ state })),
    })
  assert.equal(status(false, []), 'pending')
  assert.equal(status(false, [0]), 'pending')
  assert.equal(status(true, []), 'in_progress')
  assert.equal(status(true, [4], 2), 'in_progress')
  for (const state of [0, 1, 2]) assert.equal(status(true, [4, state]), 'in_progress')
  assert.equal(status(true, [4n, 3n, 0n]), 'disputed')
  assert.equal(status(true, [4n, 4n]), 'completed')
})
