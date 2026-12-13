<script setup>
import { projectStatus } from '@/utils/projectStatus.js'
import ProjectTitle from './ProjectTitle.vue'
import { computed, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { getProjectProfiles } from '@/api/projects.js'
import { chainId, roleOf } from '@/contracts/milelock.js'
import { useDapp } from '@/composables/useDapp.js'
import { useSidebarStore } from '@/stores/sidebar.js'
const emit = defineEmits(['names'])
const props = defineProps({
  projects: { type: Array, required: true },
  loading: Boolean,
  compact: Boolean,
  role: { type: String, default: 'all' },
  status: { type: String, default: 'all' },
  empty: { type: String, required: true },
})
const { account, deployment, walletMatchesSession } = useDapp()
const { t } = useI18n()
const sidebar = useSidebarStore()
const names = shallowRef({})
watch(names, (value) => emit('names', value))
const columns = computed(() =>
  sidebar.isMobile
    ? [{ colKey: 'id', title: t('ui.project') }]
    : [
        { colKey: 'id', title: t('ui.project'), minWidth: props.compact ? 110 : 140 },
        { colKey: 'role', title: t('dashboard.role'), minWidth: props.compact ? 88 : 110 },
        { colKey: 'accepted', title: t('dashboard.status'), minWidth: 160 },
        {
          colKey: 'milestoneCount',
          title: t('work.milestones'),
          align: 'right',
          width: props.compact ? 96 : 110,
        },
        ...(props.compact ? [] : [{ colKey: 'view', title: '', width: 80, align: 'right' }]),
      ],
)
const rows = computed(() =>
  props.projects.map((item) => ({
    id: String(item.id),
    accepted: item.accepted,
    statusKey: projectStatus(item),
    count: String(item.milestoneCount),
    role: roleOf(item, account.value),
    name: item.name,
  })),
)
const visibleRows = computed(() =>
  rows.value.filter(
    (row) =>
      (props.role === 'all' || props.role === row.role) &&
      (props.status === 'all' || row.accepted === (props.status === 'accepted')),
  ),
)
watch(
  [rows, walletMatchesSession, deployment],
  async ([items, matches, manifest], _, onCleanup) => {
    names.value = {}
    if (!matches || !manifest) return
    const projectIds = items
      .filter((row) => row.role !== 'viewer' && typeof row.name !== 'string')
      .map((row) => row.id)
    if (!projectIds.length) return
    const controller = new AbortController()
    onCleanup(() => controller.abort())
    try {
      const { profiles } = await getProjectProfiles(
        Number(chainId),
        manifest.contracts.ProjectRegistry,
        projectIds,
        controller.signal,
      )
      if (!controller.signal.aborted)
        names.value = Object.fromEntries(profiles.map(({ project_id, name }) => [project_id, name]))
    } catch {
      /* The on-chain ID remains usable without a profile. */
    }
  },
  { immediate: true },
)
function detail(id) {
  return { name: 'project-detail', params: { id } }
}
</script>
<template>
  <t-table
    :size="compact ? 'small' : 'medium'"
    row-key="id"
    :columns="columns"
    :data="visibleRows"
    :loading="loading"
    hover
  >
    <template #id="{ row }">
      <RouterLink :to="detail(row.id)">
        <ProjectTitle :id="row.id" class="project-link" :name="row.name ?? names[row.id]" />
      </RouterLink>
      <div v-if="sidebar.isMobile" class="summary">
        <t-tag :theme="row.accepted ? 'success' : 'warning'" variant="light">{{
          t(row.statusKey)
        }}</t-tag><span
          >{{ t('work.roles.' + row.role) }} · {{ t('work.milestones') }}
          <span class="numeric">{{ row.count }}</span></span
        >
      </div>
    </template>
    <template #role="{ row }">{{ t('work.roles.' + row.role) }}</template>
    <template #accepted="{ row }"
      ><t-tag :theme="row.accepted ? 'success' : 'warning'" variant="light">{{
        t(row.statusKey)
      }}</t-tag></template
    >
    <template #milestoneCount="{ row }"
      ><span class="numeric">{{ row.count }}</span></template
    >
    <template #view="{ row }">
      <RouterLink v-slot="{ navigate, href }" :to="detail(row.id)" custom>
        <t-link :href="href" theme="primary" @click="navigate">
          {{ t('ui.view') }}
        </t-link>
      </RouterLink>
    </template>
    <template #empty
      ><t-empty v-if="!loading" size="small" :title="empty" /><span v-else role="status">{{
        t('work.loading')
      }}</span></template
    >
  </t-table>
</template>
<style scoped>
.project-link {
  overflow-wrap: anywhere;
  color: var(--td-brand-color);
  text-decoration: none;
  transition: color 0.2s ease-in-out;
}
.project-link:hover {
  color: var(--td-brand-color-hover);
}
.summary {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
  color: var(--td-text-color-secondary);
  margin-top: 6px;
}
</style>
