<script setup>
import { WalletIcon } from 'tdesign-icons-vue-next'
import WithdrawButton from '@/components/common/WithdrawButton.vue'
import PageHeader from '@/components/common/PageHeader.vue'
import ProjectTable from '@/components/common/ProjectTable.vue'
import { formatEther, BrowserProvider } from 'ethers'
import { computed, onUnmounted, ref, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import WalletRecoveryDialog from '@/components/common/WalletRecoveryDialog.vue'
import { useDapp } from '@/composables/useDapp.js'
import {
  chainId,
  getContracts,
  readProjectPage,
  readRecentTasks,
  roleOf,
} from '@/contracts/milelock.js'

const { t } = useI18n({ useScope: 'global' })
const {
  wallet,
  walletReady,
  account,
  deployment,
  loadingDeployment,
  walletIssue,
  walletMatchesSession,
} = useDapp()
const ready = computed(() =>
  Boolean(deployment.value && !walletIssue.value && walletMatchesSession.value),
)
const recoveryVisible = ref(false)
const loading = ref(false)
const failed = ref(false)
const credits = ref(null)
const recent = shallowRef([])
const tasks = shallowRef([])
let requestId = 0

async function refresh() {
  const current = ++requestId
  failed.value = false
  loading.value = ready.value
  credits.value = null
  recent.value = []
  tasks.value = []
  if (!ready.value) return

  try {
    const address = account.value
    const provider = new BrowserProvider(wallet, Number(chainId), { cacheTimeout: -1 })
    const contracts = getContracts(deployment.value.contracts, provider)
    const blockTag = await provider.getBlockNumber()
    const [{ projects }, balance] = await Promise.all([
      readProjectPage(contracts.registry, blockTag),
      contracts.escrow.withdrawable(address, { blockTag }),
    ])
    if (current !== requestId) return
    credits.value = balance
    recent.value = projects.filter((project) => roleOf(project, address) !== 'viewer')
    const pending = await readRecentTasks(contracts, projects, address, blockTag)
    if (current === requestId) tasks.value = pending
  } catch {
    if (current === requestId) failed.value = true
  } finally {
    if (current === requestId) loading.value = false
  }
}

watch([ready, account, deployment], refresh, { immediate: true })
onUnmounted(() => {
  requestId++
})
</script>

<template>
  <PageHeader :title="t('dashboard.title')">
    <t-button @click="$router.push({ name: 'project-new' })">{{
      t('work.createProject')
    }}</t-button>
  </PageHeader>
  <WalletRecoveryDialog v-model="recoveryVisible" />
  <div v-if="walletIssue" role="status" class="dashboard-message">
    <span>{{ t('wallet.recovery.' + walletIssue) }}</span>
    <t-button variant="outline" size="small" @click="recoveryVisible = true">{{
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

  <div v-if="failed" class="dashboard-message" role="status">
    <span>{{ t('work.errors.read') }}</span>
    <t-button variant="outline" size="small" @click="refresh">{{ t('status.retry') }}</t-button>
  </div>

  <div v-if="ready" class="dashboard-grid">
    <t-card :title="t('dashboard.balance')">
      <div class="dashboard-balance numeric">
        <t-skeleton
          v-if="loading && credits === null"
          :row-col="[[{ width: '9rem', height: '1.5rem' }]]"
          animation="gradient"
          role="status"
          :aria-label="t('ui.loading')"
        />
        <span v-else-if="credits !== null">{{ formatEther(credits) }} ETH</span>
        <span v-else>—</span>
      </div>
      <t-space break-line align="center">
        <WithdrawButton :credits="credits" @confirmed="refresh" />
        <RouterLink v-slot="{ href, navigate }" :to="{ name: 'funds' }" custom>
          <t-link theme="primary" :href="href" @click="navigate">
            <template #prefixIcon><WalletIcon /></template>
            {{ t('funds.title') }}
          </t-link>
        </RouterLink>
      </t-space>
    </t-card>

    <t-card>
      <t-statistic
        v-if="loading || credits !== null"
        :loading="loading && credits === null"
        :title="t('ui.joined')"
        :value="recent.length"
      />
      <span v-else>—</span>
    </t-card>
    <t-card>
      <t-statistic
        v-if="!failed"
        :loading="loading"
        :title="t('dashboard.tasks')"
        :value="tasks.length"
      />
      <span v-else>—</span>
    </t-card>
    <small class="scope">{{ t('ui.scope') }}</small>
    <t-card :title="t('dashboard.tasks')" class="dashboard-tasks">
      <t-skeleton
        v-if="loading"
        theme="paragraph"
        animation="gradient"
        role="status"
        :aria-label="t('ui.loading')"
      />

      <ul v-else-if="tasks.length" class="dashboard-list">
        <li
          v-for="task in tasks"
          :key="String(task.projectId) + ':' + (task.milestoneId ?? task.action)"
        >
          <RouterLink
            class="numeric"
            :to="{
              name: 'project-detail',
              params: { id: String(task.projectId) },
              query: task.milestoneId
                ? {
                    milestone: String(task.milestoneId),
                    tab: { rule: 'disputes', deliver: 'delivery', review: 'delivery' }[task.action],
                  }
                : {},
            }"
          >
            {{ t('dashboard.actions.' + task.action) }}
            <span
              >{{ t('work.projectNumber', { id: String(task.projectId) })
              }}<template v-if="task.milestoneId">
                · {{ t('work.milestoneNumber', { id: String(task.milestoneId) }) }}</template
              ></span
            >
          </RouterLink>
        </li>
      </ul>
      <t-empty v-else-if="!failed" size="small" :title="t('dashboard.noTasks')" />
    </t-card>
    <t-card :title="t('dashboard.recent')" class="dashboard-recent">
      <template #actions>
        <RouterLink v-slot="{ href, navigate }" :to="{ name: 'projects' }" custom>
          <t-link theme="primary" :href="href" @click="navigate">{{
            t('dashboard.allProjects')
          }}</t-link>
        </RouterLink>
      </template>
      <t-skeleton
        v-if="loading && credits === null"
        theme="paragraph"
        animation="gradient"
        role="status"
        :aria-label="t('ui.loading')"
      />

      <ProjectTable
        v-else-if="credits !== null"
        :projects="recent"
        :empty="t('dashboard.noRecent')"
      />
    </t-card>
  </div>
</template>

<style scoped>
.dashboard-message {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.75rem;
}
.dashboard-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1rem;
}
.scope {
  color: var(--td-text-color-secondary);
}
.scope,
.dashboard-tasks,
.dashboard-recent {
  grid-column: 1 / -1;
}
.dashboard-list {
  margin: 0;
  padding: 0;
  list-style: none;
}
.dashboard-list a {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding: 0.625rem 0;
}
.dashboard-list span {
  color: var(--td-text-color-secondary);
}
.dashboard-balance {
  display: flex;
  align-items: center;
  min-height: 1.3em;
  line-height: 1.3;
  overflow-wrap: anywhere;
  margin-bottom: 12px;
  font-size: 1.625rem;
  font-weight: 650;
}
@media (max-width: 62rem) {
  .dashboard-grid > :first-child {
    grid-column: 1/-1;
  }
  .dashboard-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
