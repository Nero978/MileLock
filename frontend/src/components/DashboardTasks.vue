<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  ArrowRightIcon,
  CheckCircleIcon,
  FileSearchIcon,
  TaskCheckedIcon,
  TaskIcon,
  UploadIcon,
  UserCheckedIcon,
  WalletIcon,
} from 'tdesign-icons-vue-next'
import ProjectTitle from './common/ProjectTitle.vue'

const props = defineProps({
  tasks: { type: Array, required: true },
  names: { type: Object, required: true },
  loading: Boolean,
  failed: Boolean,
})
const { t } = useI18n()
const limit = 5
const expanded = ref(false)
watch(
  () => props.tasks,
  () => {
    expanded.value = false
  },
)
const visible = computed(() => (expanded.value ? props.tasks : props.tasks.slice(0, limit)))
const types = {
  accept: { icon: UserCheckedIcon },
  fund: { icon: WalletIcon, tone: 'warning' },
  deliver: { icon: UploadIcon, tab: 'delivery' },
  review: { icon: TaskCheckedIcon, tone: 'warning', tab: 'delivery' },
  rule: { icon: FileSearchIcon, tone: 'error', tab: 'disputes' },
}
function target(task) {
  return {
    name: 'project-detail',
    params: { id: String(task.projectId) },
    query: task.milestoneId
      ? { milestone: String(task.milestoneId), tab: types[task.action].tab }
      : {},
  }
}
</script>

<template>
  <t-card :body-style="{ paddingTop: 0 }">
    <template #title>
      <div class="task-heading">
        <TaskIcon aria-hidden="true" class="heading-icon" />
        <span>{{ t('dashboard.tasks') }}</span>
        <t-badge
          v-if="!loading && !failed"
          :count="tasks.length"
          show-zero
          color="var(--td-brand-color)"
        />
      </div>
    </template>
    <t-skeleton
      v-if="loading"
      theme="paragraph"
      animation="gradient"
      role="status"
      :aria-label="t('ui.loading')"
    />
    <t-list v-else-if="tasks.length" split class="tasks">
      <t-list-item
        v-for="task in visible"
        :key="String(task.projectId) + ':' + (task.milestoneId ?? task.action)"
      >
        <t-list-item-meta :title="t('dashboard.actions.' + task.action)">
          <template #image>
            <span class="task-icon" :class="types[task.action].tone">
              <component :is="types[task.action].icon" aria-hidden="true" />
            </span>
          </template>
          <template #description>
            <ProjectTitle
              v-if="names[task.projectId]"
              :id="String(task.projectId)"
              :name="names[task.projectId]"
            />
            <template v-else>{{
              t('work.projectNumber', { id: String(task.projectId) })
            }}</template>
            <template v-if="task.milestoneId">
              <span class="milestone"
                >· {{ t('work.milestoneNumber', { id: String(task.milestoneId) }) }}</span
              ></template
            >
          </template>
        </t-list-item-meta>
        <template #action>
          <RouterLink v-slot="{ href, navigate }" :to="target(task)" custom>
            <t-button theme="primary" variant="outline" size="small" :href="href" @click="navigate">
              {{ t('dashboard.go.' + task.action) }}
              <template #suffix><ArrowRightIcon aria-hidden="true" /></template>
            </t-button>
          </RouterLink>
        </template>
      </t-list-item>
    </t-list>
    <t-empty v-else-if="!failed" size="small" :title="t('dashboard.noTasks')">
      <template #image><CheckCircleIcon class="complete" aria-hidden="true" /></template>
    </t-empty>
    <t-button
      v-if="tasks.length > limit"
      class="expand-tasks"
      block
      variant="text"
      theme="primary"
      :aria-expanded="expanded"
      @click="expanded = !expanded"
    >
      {{ expanded ? t('dashboard.fewerTasks') : t('dashboard.showTasks', { count: tasks.length }) }}
    </t-button>
  </t-card>
</template>

<style scoped>
.task-heading {
  display: flex;
  align-items: center;
  gap: 8px;
}
/* This count belongs in the title flow, not over the corner of an icon. */
.task-heading :deep(.t-badge) {
  display: flex;
}
.task-heading :deep(.t-badge--circle) {
  position: static;
  transform: none;
}
.heading-icon {
  color: var(--td-brand-color);
  font-size: 20px;
}
.expand-tasks {
  margin-top: 12px;
}
.complete {
  color: var(--td-success-color);
  font-size: 32px;
}
.task-icon {
  display: grid;
  place-items: center;
  height: 100%;
  font-size: 22px;
  color: var(--td-brand-color);
  background: var(--td-brand-color-light);
}
.warning {
  color: var(--td-warning-color);
  background: var(--td-warning-color-light);
}
.error {
  color: var(--td-error-color);
  background: var(--td-error-color-light);
}
.tasks {
  --task-icon-size: 40px;
}
.tasks :deep(.t-list-item__meta-avatar) {
  width: var(--task-icon-size);
  height: var(--task-icon-size);
}
.tasks :deep(.t-list-item:first-child) {
  padding-top: 0;
}
.tasks :deep(.t-list-item:last-child) {
  padding-bottom: 0;
}
.milestone {
  margin-inline-start: 4px;
  display: inline-block;
}
.tasks :deep(.t-list-item__meta-title) {
  margin-bottom: 4px;
  font: var(--td-font-title-small);
}
.tasks :deep(.t-list-item) {
  padding-inline: 0;
}
.tasks :deep(.t-list-item__meta) {
  align-items: center;
  max-width: 100%;
  min-width: 0;
}
.tasks :deep(.t-list-item__meta-content) {
  min-width: 0;
}
.tasks :deep(.t-list-item__meta-description) {
  margin-right: 12px;
  color: var(--td-text-color-secondary);
  overflow-wrap: anywhere;
}
@media (max-width: 540px) {
  .tasks :deep(.t-list-item-main) {
    align-items: flex-start;
    flex-direction: column;
    gap: 8px;
  }
  .tasks :deep(.t-list-item__action) {
    margin-left: calc(var(--task-icon-size) + var(--td-comp-margin-l));
  }
  .tasks :deep(.t-list-item__meta-description) {
    margin-right: 0;
  }
}
</style>
