import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createAppI18n } from '@/i18n/index.js'
import { projectStatus } from '@/utils/projectStatus.js'

test('project status follows milestone creation and acceptance', () => {
  const project = { accepted: false, milestoneCount: 0n }
  const { global } = createAppI18n('zh-CN')
  assert.equal(global.t(projectStatus(project)), '等待客户添加里程碑')
  assert.equal(global.t('work.acceptMilestoneHint'), '请等待客户添加至少一个里程碑后再接受项目。')
  project.milestoneCount = 1n
  assert.equal(global.t(projectStatus(project)), '等待服务方接受')
  project.accepted = true
  assert.equal(projectStatus(project), 'work.accepted')
})
