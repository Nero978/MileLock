<script setup>
import DataSkeleton from '../../components/common/DataSkeleton.vue'
import { BrowserProvider } from 'ethers'
import { computed, onUnmounted, reactive, ref, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import WalletRecoveryDialog from '../../components/common/WalletRecoveryDialog.vue'
import { useDapp } from '../../composables/useDapp.js'
import {
  chainId,
  getContracts,
  projectIdOf,
  readProjectPage,
  roleOf,
} from '../../contracts/milelock.js'

const { t } = useI18n({ useScope: 'global' })
const router = useRouter()
const { account, wallet, walletReady, onSepolia, deployment, loadingDeployment, walletIssue } =
  useDapp()
const ready = computed(() => Boolean(account.value && onSepolia.value && deployment.value))
const recovery = ref(false)
const search = reactive({ id: '' })
const searchError = ref(false)
const projects = shallowRef([])
const next = ref(null)
const pages = shallowRef([null])
const loading = ref(false)
const failed = ref(false)
const role = ref('all')
const status = ref('all')
const visibleProjects = computed(() =>
  projects.value.filter(
    (item) =>
      (role.value === 'all' || roleOf(item, account.value) === role.value) &&
      (status.value === 'all' || item.accepted === (status.value === 'accepted')),
  ),
)
const roleOptions = computed(() => [
  { value: 'all', label: t('dashboard.allRoles') },
  ...['client', 'freelancer', 'arbitrator', 'viewer'].map((value) => ({
    value,
    label: t('work.roles.' + value),
  })),
])
const statusOptions = computed(() => [
  { value: 'all', label: t('dashboard.allStatuses') },
  { value: 'accepted', label: t('work.accepted') },
  { value: 'pending', label: t('work.awaitingAcceptance') },
])
const columns = computed(() => [
  { colKey: 'id', title: t('work.projectId'), minWidth: 128 },
  { colKey: 'role', title: t('dashboard.role'), minWidth: 130 },
  { colKey: 'accepted', title: t('dashboard.status'), minWidth: 178 },
  { colKey: 'milestoneCount', title: t('work.milestones'), align: 'right', minWidth: 124 },
])
let requestId = 0

async function loadPage(cursor = pages.value.at(-1)) {
  const current = ++requestId
  failed.value = false
  loading.value = ready.value
  projects.value = []
  next.value = null
  if (!ready.value) return

  try {
    const provider = new BrowserProvider(wallet, Number(chainId), { cacheTimeout: -1 })
    const { registry } = getContracts(deployment.value.contracts, provider)
    const result = await readProjectPage(registry, await provider.getBlockNumber(), cursor)
    if (current !== requestId) return
    projects.value = result.projects.map((item) => ({
      ...item,
      id: String(item.id),
      milestoneCount: String(item.milestoneCount),
    }))
    next.value = result.next
  } catch {
    if (current === requestId) failed.value = true
  } finally {
    if (current === requestId) loading.value = false
  }
}

watch(
  [ready, account, deployment],
  () => {
    pages.value = [null]
    void loadPage()
  },
  { immediate: true },
)
onUnmounted(() => {
  requestId++
})

function older() {
  if (next.value === null || loading.value) return
  pages.value = [...pages.value, next.value]
  void loadPage()
}

function newer() {
  if (pages.value.length <= 1 || loading.value) return
  pages.value = pages.value.slice(0, -1)
  void loadPage()
}

function openProject() {
  const id = projectIdOf(search.id.trim())
  searchError.value = id === null
  if (id !== null) return router.push({ name: 'project-detail', params: { id: String(id) } })
}
</script>

<template>
  <section class="intro list-toolbar">
    <t-title level="h1">{{ t('ui.projects') }}</t-title>
    <t-button @click="router.push({ name: 'project-new' })">{{ t('work.createProject') }}</t-button>
  </section>
  <WalletRecoveryDialog v-model="recovery" />
  <t-card>
    <t-form :data="search" layout="inline" @submit="openProject">
      <t-form-item :label="t('work.projectId')" name="id">
        <t-input v-model="search.id" maxlength="78" :input-props="{ inputmode: 'numeric' }" />
      </t-form-item>
      <t-form-item
        ><t-button type="submit" variant="outline">{{ t('work.open') }}</t-button></t-form-item
      >
    </t-form>
    <t-alert v-if="searchError" theme="error" :message="t('work.errors.projectId')" />
  </t-card>

  <div v-if="walletIssue && !ready" class="list-toolbar" role="status">
    <p>{{ t('wallet.recovery.' + walletIssue) }}</p>
    <t-button variant="outline" size="small" @click="recovery = true">{{
      t('wallet.recovery.open')
    }}</t-button>
  </div>
  <p v-else-if="!loadingDeployment && !deployment" role="status">{{ t('work.noDeployment') }}</p>
  <DataSkeleton v-if="loadingDeployment || !walletReady" />
  <div v-if="failed" class="list-toolbar" role="status">
    <p>{{ t('work.errors.read') }}</p>
    <t-button variant="outline" size="small" @click="loadPage()">{{ t('status.retry') }}</t-button>
  </div>

  <t-card v-if="ready && !failed" class="list-card">
    <div class="list-filters">
      <span>{{ t('dashboard.filterPage') }}</span>
      <t-select v-model="role" :options="roleOptions" :aria-label="t('dashboard.allRoles')" />
      <t-select
        v-model="status"
        :options="statusOptions"
        :aria-label="t('dashboard.allStatuses')"
      />
    </div>
    <t-table row-key="id" :columns="columns" :data="visibleProjects" :loading="loading" hover>
      <template #id="{ row }">
        <RouterLink class="numeric" :to="{ name: 'project-detail', params: { id: row.id } }">{{
          t('work.projectNumber', { id: row.id })
        }}</RouterLink>
      </template>
      <template #role="{ row }">{{ t('work.roles.' + roleOf(row, account)) }}</template>
      <template #accepted="{ row }"
        ><t-tag :theme="row.accepted ? 'success' : 'warning'" variant="light">{{
          t(row.accepted ? 'work.accepted' : 'work.awaitingAcceptance')
        }}</t-tag></template
      >
      <template #milestoneCount="{ row }"
        ><span class="numeric">{{ row.milestoneCount }}</span></template
      >
      <template #empty
        ><t-empty v-if="!loading" size="small" :title="t('dashboard.noProjects')" /><span
          v-else
          role="status"
          >{{ t('work.loading') }}</span
        ></template
      >
    </t-table>
    <div v-if="pages.length > 1 || next !== null" class="list-pagination">
      <t-button variant="outline" :disabled="loading || pages.length <= 1" @click="newer">{{
        t('dashboard.newer')
      }}</t-button>
      <t-button variant="outline" :disabled="next === null" @click="older">{{
        t('dashboard.older')
      }}</t-button>
    </div>
  </t-card>
</template>

<style scoped>
.list-toolbar,
.list-filters,
.list-pagination {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
}
.list-toolbar {
  justify-content: space-between;
}
.list-card {
  margin-block-start: 1rem;
}
.list-filters :deep(.t-select) {
  width: min(100%, 15rem);
}
.list-filters {
  margin-bottom: 1rem;
}
.list-pagination {
  margin-top: 1rem;
  justify-content: flex-end;
}
.numeric {
  overflow-wrap: anywhere;
  color: var(--td-brand-color);
}
</style>
