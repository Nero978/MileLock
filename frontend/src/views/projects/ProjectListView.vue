<script setup>
import { statusThemes } from '@/utils/projectStatus.js'
import PageHeader from '@/components/common/PageHeader.vue'
import ProjectTable from '@/components/common/ProjectTable.vue'
import { computed, onUnmounted, reactive, ref, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { listProjects } from '@/api/projects.js'
import WalletRecoveryDialog from '@/components/common/WalletRecoveryDialog.vue'
import { useDapp } from '@/composables/useDapp.js'
import { chainId } from '@/contracts/milelock.js'

const { t } = useI18n({ useScope: 'global' })
const router = useRouter()
const {
  account,
  walletReady,
  onSepolia,
  deployment,
  loadingDeployment,
  walletIssue,
  walletMatchesSession,
} = useDapp()
const ready = computed(() =>
  Boolean(account.value && onSepolia.value && deployment.value && walletMatchesSession.value),
)
const recovery = ref(false)
const search = reactive({ title: '' })
const titleQuery = ref('')
const projects = shallowRef([])
const next = ref(null)
const pages = shallowRef([null])
const loading = ref(false)
const failed = ref(false)
const role = ref('all')
const status = ref('all')
const roleOptions = computed(() => [
  { value: 'all', label: t('dashboard.allRoles') },
  ...['client', 'freelancer', 'arbitrator', 'viewer'].map((value) => ({
    value,
    label: t('work.roles.' + value),
  })),
])
const statusOptions = computed(() => [
  { value: 'all', label: t('dashboard.allStatuses') },
  ...Object.keys(statusThemes).map((value) => ({ value, label: t('projectStatus.' + value) })),
])
const searching = ref(false)
let requestId = 0

async function loadPage(cursor = pages.value.at(-1)) {
  const current = ++requestId
  failed.value = false
  loading.value = ready.value
  projects.value = []
  next.value = null
  if (!ready.value) {
    searching.value = false
    return
  }

  try {
    const result = await listProjects(Number(chainId), deployment.value.contracts.ProjectRegistry, {
      before: cursor,
      limit: 12,
      role: role.value,
      status: status.value,
      title: titleQuery.value || undefined,
    })
    if (current !== requestId) return
    projects.value = result.projects.map((project) => ({
      id: BigInt(project.project_id),
      client: project.client,
      freelancer: project.freelancer,
      arbitrator: project.arbitrator,
      status: project.status,
      accepted: project.accepted,
      milestoneCount: BigInt(project.milestone_count),
      name: project.name,
    }))
    next.value = result.next
  } catch {
    if (current === requestId) failed.value = true
  } finally {
    if (current === requestId) {
      loading.value = false
      searching.value = false
    }
  }
}

watch(
  [ready, account, deployment, role, status, titleQuery],
  () => {
    pages.value = [null]
    void loadPage(null)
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

function searchProjects() {
  if (loading.value || searching.value || !ready.value || titleQuery.value === search.title.trim())
    return
  searching.value = true
  titleQuery.value = search.title.trim()
}
</script>

<template>
  <PageHeader :title="t('ui.projects')">
    <t-button @click="router.push({ name: 'project-new' })">{{ t('work.createProject') }}</t-button>
  </PageHeader>
  <WalletRecoveryDialog v-model="recovery" />
  <t-card body-class-name="feedback-stack feedback-region">
    <div class="list-filters">
      <t-form :disabled="loading || !ready" :data="search" @submit="searchProjects">
        <t-input
          v-model="search.title"
          clearable
          :placeholder="t('work.profile.name')"
          :aria-label="t('work.profile.name')"
          maxlength="120"
        />
        <t-button :loading="searching" type="submit" variant="outline">{{
          t('ui.search')
        }}</t-button>
      </t-form>
      <template v-if="ready">
        <t-select v-model="role" :options="roleOptions" :aria-label="t('dashboard.allRoles')" />
        <t-select
          v-model="status"
          :options="statusOptions"
          :aria-label="t('dashboard.allStatuses')"
        />
      </template>
    </div>
    <div v-if="walletIssue && !ready" class="list-toolbar" role="status">
      <p>{{ t('wallet.recovery.' + walletIssue) }}</p>
      <t-button variant="outline" size="small" @click="recovery = true">{{
        t('wallet.recovery.open')
      }}</t-button>
    </div>
    <p v-else-if="!loadingDeployment && !deployment" role="status">{{ t('work.noDeployment') }}</p>
    <t-skeleton
      v-if="loadingDeployment || !walletReady"
      theme="paragraph"
      animation="gradient"
      role="status"
      :aria-label="t('ui.loading')"
    />

    <div v-if="failed" class="list-toolbar" role="status">
      <p>{{ t('work.errors.read') }}</p>
      <t-button variant="outline" size="small" @click="loadPage()">{{
        t('status.retry')
      }}</t-button>
    </div>

    <ProjectTable
      v-if="ready && !failed"
      :projects="projects"
      :empty="t('dashboard.noProjects')"
      :loading="loading"
    />
    <div v-if="!failed && (pages.length > 1 || next !== null)" class="list-pagination">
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
.list-toolbar p {
  margin: 0;
}
.list-filters form {
  display: flex;
  gap: 8px;
  flex: 1 1 260px;
  min-width: 0;
  max-width: 400px;
  margin-right: auto;
}
.list-filters :deep(.t-select__wrap) {
  flex: 0 1 160px;
  min-width: 0;
}
@media (max-width: 640px) {
  .list-filters form,
  .list-filters span {
    flex-basis: 100%;
    max-width: none;
  }
  .list-filters :deep(.t-select__wrap) {
    flex: 1 1 110px;
  }
}
.list-pagination {
  justify-content: flex-end;
}
</style>
