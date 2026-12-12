<script setup>
import { computed, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { getProjectProfile } from '../../api/projects.js'
import { chainId, roleOf } from '../../contracts/milelock.js'
import { useDapp } from '../../composables/useDapp.js'
import { useSidebarStore } from '../../stores/sidebar.js'
const props = defineProps({
  projects: { type: Array, required: true },
  loading: Boolean,
  role: { type: String, default: 'all' },
  status: { type: String, default: 'all' },
  empty: { type: String, required: true },
})
const { account, deployment, walletMatchesSession } = useDapp()
const { t } = useI18n()
const sidebar = useSidebarStore()
const names = shallowRef({})
const columns = computed(() =>
  sidebar.isMobile
    ? [{ colKey: 'id', title: t('ui.project') }]
    : [
        { colKey: 'id', title: t('ui.project'), minWidth: 140 },
        { colKey: 'role', title: t('dashboard.role'), minWidth: 110 },
        { colKey: 'accepted', title: t('dashboard.status'), minWidth: 160 },
        { colKey: 'milestoneCount', title: t('work.milestones'), align: 'right', width: 110 },
        { colKey: 'view', title: '', width: 80, align: 'right' },
      ],
)
const rows = computed(() =>
  props.projects.map((item) => ({
    id: String(item.id),
    accepted: item.accepted,
    count: String(item.milestoneCount),
    role: roleOf(item, account.value),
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
    let stale = false
    onCleanup(() => {
      stale = true
    })
    const pending = items.filter((row) => row.role !== 'viewer')
    async function readNames() {
      while (!stale && pending.length) {
        const { id } = pending.shift()
        try {
          const { name } = await getProjectProfile(
            Number(chainId),
            manifest.contracts.ProjectRegistry,
            id,
          )
          if (!stale && name) names.value = { ...names.value, [id]: name }
        } catch {
          /* The on-chain ID remains usable without a profile. */
        }
      }
    }
    await Promise.all(Array.from({ length: 3 }, readNames))
  },
  { immediate: true },
)
function detail(id) {
  return { name: 'project-detail', params: { id } }
}
</script>
<template>
  <t-table row-key="id" :columns="columns" :data="visibleRows" :loading="loading" hover>
    <template #id="{ row }">
      <RouterLink class="project-link" :to="detail(row.id)"
        >{{ names[row.id] }}
        <span class="numeric">{{
          names[row.id] ? '#' + row.id : t('work.projectNumber', { id: row.id })
        }}</span></RouterLink
      >
      <div v-if="sidebar.isMobile" class="summary">
        <t-tag :theme="row.accepted ? 'success' : 'warning'" variant="light">{{
          t(row.accepted ? 'work.accepted' : 'work.awaitingAcceptance')
        }}</t-tag><span
          >{{ t('work.roles.' + row.role) }} · {{ t('work.milestones') }}
          <span class="numeric">{{ row.count }}</span></span
        >
      </div>
    </template>
    <template #role="{ row }">{{ t('work.roles.' + row.role) }}</template>
    <template #accepted="{ row }"
      ><t-tag :theme="row.accepted ? 'success' : 'warning'" variant="light">{{
        t(row.accepted ? 'work.accepted' : 'work.awaitingAcceptance')
      }}</t-tag></template
    >
    <template #milestoneCount="{ row }"
      ><span class="numeric">{{ row.count }}</span></template
    >
    <template #view="{ row }"
      ><RouterLink class="project-link" :to="detail(row.id)">{{
        t('ui.view')
      }}</RouterLink></template
    >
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
}
.project-link:hover {
  text-decoration: underline;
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
