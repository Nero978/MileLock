<script setup>
import { BrowserProvider } from 'ethers'
import { Button, Card, Form, FormItem, Input, Select, Tag, Title } from 'tdesign-vue-next'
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
const { account, wallet, onSepolia, deployment, loadingDeployment, walletIssue } = useDapp()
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
    projects.value = result.projects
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
    <Title level="h1">{{ t('ui.projects') }}</Title>
    <Button @click="router.push({ name: 'project-new' })">{{ t('work.createProject') }}</Button>
  </section>
  <WalletRecoveryDialog v-model="recovery" />
  <Card>
    <Form :data="search" layout="inline" @submit="openProject">
      <FormItem :label="t('work.projectId')" name="id">
        <Input v-model="search.id" maxlength="78" :input-props="{ inputmode: 'numeric' }" />
      </FormItem>
      <FormItem
        ><Button type="submit" variant="outline">{{ t('work.open') }}</Button></FormItem
      >
    </Form>
    <p v-if="searchError" role="alert">{{ t('work.errors.projectId') }}</p>
  </Card>

  <div v-if="walletIssue && !ready" class="list-toolbar" role="status">
    <p>{{ t('wallet.recovery.' + walletIssue) }}</p>
    <Button variant="outline" size="small" @click="recovery = true">{{
      t('wallet.recovery.open')
    }}</Button>
  </div>
  <p v-else-if="!loadingDeployment && !deployment" role="status">{{ t('work.noDeployment') }}</p>
  <p v-if="loadingDeployment || loading" role="status">{{ t('work.loading') }}</p>
  <div v-if="failed" class="list-toolbar" role="status">
    <p>{{ t('work.errors.read') }}</p>
    <Button variant="outline" size="small" @click="loadPage()">{{ t('status.retry') }}</Button>
  </div>

  <Card v-if="ready && !loading && !failed" class="list-card">
    <div class="list-filters">
      <span>{{ t('dashboard.filterPage') }}</span>
      <Select v-model="role" :options="roleOptions" :aria-label="t('dashboard.allRoles')" />
      <Select v-model="status" :options="statusOptions" :aria-label="t('dashboard.allStatuses')" />
    </div>
    <ul v-if="visibleProjects.length" class="project-list">
      <li v-for="item in visibleProjects" :key="String(item.id)">
        <RouterLink :to="{ name: 'project-detail', params: { id: String(item.id) } }">{{
          t('work.projectNumber', { id: String(item.id) })
        }}</RouterLink>
        <Tag variant="light">{{ t('work.roles.' + roleOf(item, account)) }}</Tag>
        <span>{{ t(item.accepted ? 'work.accepted' : 'work.awaitingAcceptance') }}</span>
      </li>
    </ul>
    <p v-else>{{ t('dashboard.noProjects') }}</p>
    <div v-if="pages.length > 1 || next !== null" class="list-pagination">
      <Button variant="outline" :disabled="pages.length <= 1" @click="newer">{{
        t('dashboard.newer')
      }}</Button>
      <Button variant="outline" :disabled="next === null" @click="older">{{
        t('dashboard.older')
      }}</Button>
    </div>
  </Card>
</template>

<style scoped>
.list-toolbar,
.list-filters,
.list-pagination,
.project-list li {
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
.project-list {
  list-style: none;
  padding: 0;
}
.project-list li {
  padding-block: 0.625rem;
  border-bottom: 1px solid var(--td-component-border);
}
</style>
