<script setup>
import { BrowserProvider, formatEther, isError } from 'ethers'
import { Button, Card, MessagePlugin, Tag, Title } from 'tdesign-vue-next'
import { computed, onUnmounted, ref, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import WalletRecoveryDialog from '../components/common/WalletRecoveryDialog.vue'
import { useDapp } from '../composables/useDapp.js'
import {
  chainId,
  explorer,
  getContracts,
  readProjectPage,
  readRecentTasks,
  roleOf,
} from '../contracts/milelock.js'

const { t } = useI18n({ useScope: 'global' })
const { wallet, account, deployment, loadingDeployment, walletIssue, walletMatchesSession } =
  useDapp()
const ready = computed(() =>
  Boolean(deployment.value && !walletIssue.value && walletMatchesSession.value),
)
const recoveryVisible = ref(false)
const loading = ref(false)
const failed = ref(false)
const withdrawing = ref(false)
const credits = ref(null)
const recent = shallowRef([])
const tasks = shallowRef([])
const transactionHash = ref('')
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
    recent.value = projects.filter((project) => roleOf(project, address) !== 'viewer').slice(0, 5)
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

async function withdraw() {
  if (!ready.value || withdrawing.value || !credits.value) return
  withdrawing.value = true
  transactionHash.value = ''
  try {
    const provider = new BrowserProvider(wallet, Number(chainId), { cacheTimeout: -1 })
    await provider.getNetwork()
    const signer = await provider.getSigner(account.value)
    const { escrow } = getContracts(deployment.value.contracts, signer)
    const sent = await escrow.withdraw()
    transactionHash.value = sent.hash
    try {
      await sent.wait(1)
    } catch (error) {
      if (!isError(error, 'TRANSACTION_REPLACED') || error.cancelled) throw error
      transactionHash.value = error.receipt.hash
    }
    MessagePlugin.success(t('work.tx.confirmed'))
    await refresh()
  } catch (error) {
    const key = isError(error, 'ACTION_REJECTED')
      ? 'work.tx.declined'
      : isError(error, 'TRANSACTION_REPLACED') && error.cancelled
        ? 'work.tx.cancelled'
        : 'work.errors.transaction'
    MessagePlugin.warning(t(key))
  } finally {
    withdrawing.value = false
  }
}
</script>

<template>
  <section class="intro dashboard-intro">
    <Title level="h1">{{ t('dashboard.title') }}</Title>
    <Button @click="$router.push({ name: 'project-new' })">{{ t('work.createProject') }}</Button>
  </section>
  <WalletRecoveryDialog v-model="recoveryVisible" />
  <div v-if="walletIssue" role="status" class="dashboard-message">
    <span>{{ t('wallet.recovery.' + walletIssue) }}</span>
    <Button variant="outline" size="small" @click="recoveryVisible = true">{{
      t('wallet.recovery.open')
    }}</Button>
  </div>
  <p v-else-if="!loadingDeployment && !deployment" role="status">{{ t('work.noDeployment') }}</p>
  <p v-if="loadingDeployment || loading" role="status">{{ t('work.loading') }}</p>
  <div v-if="failed" class="dashboard-message" role="status">
    <span>{{ t('work.errors.read') }}</span>
    <Button variant="outline" size="small" @click="refresh">{{ t('status.retry') }}</Button>
  </div>

  <div v-if="ready" class="dashboard-grid">
    <Card :title="t('dashboard.tasks')" class="dashboard-tasks">
      <ul v-if="tasks.length" class="dashboard-list">
        <li
          v-for="task in tasks"
          :key="String(task.projectId) + ':' + (task.milestoneId ?? task.action)"
        >
          <RouterLink
            :to="{
              name: 'project-detail',
              params: { id: String(task.projectId) },
              query: task.milestoneId ? { milestone: String(task.milestoneId) } : {},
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
      <p v-else-if="!loading && !failed">{{ t('dashboard.noTasks') }}</p>
    </Card>
    <Card :title="t('dashboard.balance')">
      <p v-if="credits !== null" class="dashboard-balance">{{ formatEther(credits) }} ETH</p>
      <Button :loading="withdrawing" :disabled="!credits || withdrawing" @click="withdraw">{{
        t('work.withdraw')
      }}</Button>
      <p v-if="transactionHash">
        <a :href="explorer + '/tx/' + transactionHash" target="_blank" rel="noopener noreferrer">{{
          t('work.tx.explorer')
        }}</a>
      </p>
    </Card>
    <Card :title="t('dashboard.recent')" class="dashboard-recent">
      <template #actions
        ><RouterLink :to="{ name: 'projects' }">{{
          t('dashboard.allProjects')
        }}</RouterLink></template
      >
      <ul v-if="recent.length" class="dashboard-list">
        <li v-for="item in recent" :key="String(item.id)">
          <RouterLink :to="{ name: 'project-detail', params: { id: String(item.id) } }">
            {{ t('work.projectNumber', { id: String(item.id) }) }}
            <Tag variant="light">{{ t('work.roles.' + roleOf(item, account)) }}</Tag>
          </RouterLink>
        </li>
      </ul>
      <p v-else-if="!loading && !failed">{{ t('dashboard.noRecent') }}</p>
    </Card>
  </div>
</template>

<style scoped>
.dashboard-intro,
.dashboard-message {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.75rem;
}
.dashboard-grid {
  display: grid;
  align-items: start;
  grid-template-columns: minmax(0, 2fr) minmax(0, 1fr);
  gap: 1rem;
}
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
  font-size: 1.375rem;
  font-weight: 650;
}
@media (max-width: 48rem) {
  .dashboard-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
