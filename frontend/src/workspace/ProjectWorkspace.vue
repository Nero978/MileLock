<script setup>
import { BrowserProvider, formatEther, isError } from 'ethers'
import { Button, Card, Tag } from 'tdesign-vue-next'
import { computed, reactive, ref, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import {
  chainId,
  createdProjectId,
  explorer,
  getContracts,
  projectIdOf,
  readProject,
  readRecentProjects,
  roleOf,
} from './contracts.js'
import { milestoneTerms, projectParticipants, WorkspaceInputError } from './inputs.js'
import MilestoneActions from './MilestoneActions.vue'
import TermsFields from './TermsFields.vue'
import { useDapp } from './useDapp.js'
import WalletCard from './WalletCard.vue'

const { t } = useI18n({ useScope: 'global' })
const { account, wallet, onSepolia, deployment, loadingDeployment, authenticated } = useDapp()
const route = useRoute()
const router = useRouter()

const canRead = computed(() => Boolean(account.value && onSepolia.value && deployment.value))
const projectId = computed(() => projectIdOf(route.query.project))
const project = shallowRef(null)
const recent = shallowRef([])
const credits = ref(0n)
const role = computed(() => (project.value ? roleOf(project.value, account.value) : 'viewer'))
const activeMilestoneId = ref('')
const activeMilestone = computed(() => {
  const milestones = project.value?.milestones ?? []
  return milestones.find(({ id }) => String(id) === activeMilestoneId.value) ?? milestones[0]
})
const searchId = ref('')
const newProject = reactive({ freelancer: '', arbitrator: '' })
const terms = ref({ amount: '', dueAt: '', scope: '' })
const readStatus = ref('')
const loading = ref(false)
const busy = ref(false)
const transaction = ref({ key: '', hash: '' })
let readVersion = 0

async function refresh() {
  const version = ++readVersion
  readStatus.value = ''
  loading.value = false
  if (!canRead.value) {
    project.value = null
    recent.value = []
    credits.value = 0n
    return
  }

  loading.value = true
  const selected = projectId.value
  if (project.value?.id !== selected) project.value = null
  try {
    const provider = new BrowserProvider(wallet, Number(chainId), { cacheTimeout: -1 })
    const contracts = getContracts(deployment.value.contracts, provider)
    const blockTag = await provider.getBlockNumber()
    const results = await Promise.all([
      readRecentProjects(contracts.registry, blockTag),
      contracts.escrow.withdrawable(account.value, { blockTag }),
      selected === null ? null : readProject(contracts, selected, blockTag),
    ])
    if (version !== readVersion) return
    ;[recent.value, credits.value, project.value] = results
    if (route.query.project && !project.value) readStatus.value = 'work.errors.projectMissing'
  } catch {
    if (version === readVersion) readStatus.value = 'work.errors.read'
  } finally {
    if (version === readVersion) loading.value = false
  }
}

watch([canRead, account, projectId], refresh, { immediate: true })

async function openProject(id) {
  const value = projectIdOf(String(id).trim())
  if (value === null) {
    readStatus.value = 'work.errors.projectId'
    return
  }
  await router.replace({ query: { project: String(value) } })
}

async function execute(operation, options = {}) {
  if (busy.value || !canRead.value || !authenticated.value) return
  busy.value = true
  transaction.value = { key: 'work.tx.sign', hash: '' }
  try {
    const provider = new BrowserProvider(wallet, Number(chainId), { cacheTimeout: -1 })
    await provider.getNetwork()
    const signer = await provider.getSigner(account.value)
    const contracts = getContracts(deployment.value.contracts, signer)
    const sent = await operation(contracts)
    transaction.value = { key: 'work.tx.pending', hash: sent.hash }
    let receipt
    try {
      receipt = await sent.wait(1)
    } catch (error) {
      if (!isError(error, 'TRANSACTION_REPLACED') || error.cancelled) throw error
      receipt = error.receipt
    }

    transaction.value = { key: 'work.tx.confirmed', hash: receipt.hash }
    if (options.created) {
      const id = createdProjectId(contracts.registry, receipt)
      newProject.freelancer = ''
      newProject.arbitrator = ''
      if (id !== null) await openProject(id)
      else await refresh()
    } else {
      await refresh()
    }
  } catch (error) {
    const contractError = {
      Unauthorized: 'work.errors.unauthorized',
      InvalidState: 'work.errors.state',
      InvalidInput: 'work.errors.input',
      PaymentFailed: 'work.errors.payment',
    }[error?.revert?.name]
    transaction.value = {
      hash: transaction.value.hash,
      key:
        error instanceof WorkspaceInputError
          ? error.message
          : error?.code === 4001 || isError(error, 'ACTION_REJECTED')
            ? 'work.tx.declined'
            : isError(error, 'TRANSACTION_REPLACED') && error.cancelled
              ? 'work.tx.cancelled'
              : (contractError ?? 'work.errors.transaction'),
    }
  } finally {
    busy.value = false
  }
}

function createProject() {
  return execute(
    ({ registry }) =>
      registry.createProject(
        ...projectParticipants(account.value, newProject.freelancer, newProject.arbitrator),
      ),
    { created: true },
  )
}

function addMilestone() {
  return execute(({ registry }) =>
    registry.addMilestone(project.value.id, ...milestoneTerms(terms.value)),
  )
}
</script>

<template>
  <section class="intro workspace-intro">
    <h1>{{ t('work.title') }}</h1>
    <p>{{ t('work.description') }}</p>
  </section>
  <div class="workspace-layout">
    <aside class="workspace-sidebar">
      <WalletCard />
      <Card v-if="canRead" :title="t('work.balances')">
        <p>{{ t('work.withdrawable', { amount: formatEther(credits) }) }}</p>
        <Button
          :disabled="busy || credits === 0n || !authenticated"
          @click="execute(({ escrow }) => escrow.withdraw())"
        >
          {{ t('work.withdraw') }}
        </Button>
      </Card>
      <Card v-if="canRead" :title="t('work.projects')">
        <form class="workspace-form" @submit.prevent="openProject(searchId)">
          <label>
            <span>{{ t('work.projectId') }}</span>
            <input
              v-model="searchId"
              required
              inputmode="numeric"
              pattern="[1-9][0-9]*"
              maxlength="78"
            />
          </label>
          <Button type="submit" variant="outline">{{ t('work.open') }}</Button>
        </form>
        <ul v-if="recent.length" class="project-list">
          <li v-for="item in recent" :key="String(item.id)">
            <RouterLink :to="{ path: '/projects', query: { project: String(item.id) } }">
              {{ t('work.projectNumber', { id: String(item.id) }) }}
              <span>{{ t('work.roles.' + roleOf(item, account)) }}</span>
            </RouterLink>
          </li>
        </ul>
      </Card>
    </aside>

    <div class="workspace-detail">
      <p v-if="!deployment" role="status">
        {{ t(loadingDeployment ? 'deployment.loading' : 'work.noDeployment') }}
      </p>
      <p v-else-if="!canRead" role="status">{{ t('work.connectPrompt') }}</p>

      <div v-if="transaction.key" class="workspace-notice" role="status">
        {{ t(transaction.key) }}
        <a
          v-if="transaction.hash"
          :href="explorer + '/tx/' + transaction.hash"
          target="_blank"
          rel="noopener noreferrer"
        >
          {{ t('work.tx.explorer') }}
        </a>
      </div>
      <p v-if="readStatus" role="status">{{ t(readStatus) }}</p>

      <template v-if="canRead">
        <Card v-if="authenticated" :title="t('work.createProject')">
          <form class="workspace-form" @submit.prevent="createProject">
            <div class="form-columns">
              <label>
                <span>{{ t('work.roles.freelancer') }}</span>
                <input
                  v-model="newProject.freelancer"
                  required
                  autocomplete="off"
                  placeholder="0x…"
                />
              </label>
              <label>
                <span>{{ t('work.roles.arbitrator') }}</span>
                <input
                  v-model="newProject.arbitrator"
                  required
                  autocomplete="off"
                  placeholder="0x…"
                />
              </label>
            </div>
            <Button type="submit" :disabled="busy">{{ t('work.createProject') }}</Button>
          </form>
        </Card>
        <p v-else role="status">{{ t('work.auth.required') }}</p>

        <Card v-if="project" :title="t('work.projectNumber', { id: String(project.id) })">
          <template #actions>
            <Button size="small" variant="outline" :loading="loading" @click="refresh">
              {{ t('status.retry') }}
            </Button>
          </template>
          <p>
            <Tag theme="primary" variant="light">{{ t('work.roles.' + role) }}</Tag>
            {{ t(project.accepted ? 'work.accepted' : 'work.awaitingAcceptance') }}
          </p>
          <dl class="project-roles">
            <template v-for="key in ['client', 'freelancer', 'arbitrator']" :key="key">
              <dt>{{ t('work.roles.' + key) }}</dt>
              <dd class="wallet-address">{{ project[key] }}</dd>
            </template>
          </dl>
          <form
            v-if="authenticated && role === 'client' && !project.accepted"
            class="workspace-form"
            @submit.prevent="addMilestone"
          >
            <h3>{{ t('work.addMilestone') }}</h3>
            <TermsFields v-model="terms" />
            <p class="input-hint">{{ t('work.hashNote') }}</p>
            <Button type="submit" :disabled="busy">{{ t('work.addMilestone') }}</Button>
          </form>
          <Button
            v-if="authenticated && role === 'freelancer' && !project.accepted"
            :disabled="busy || !project.milestoneCount"
            @click="
              execute(({ registry }) => registry.acceptProject(project.id, project.milestoneCount))
            "
          >
            {{ t('work.acceptProject') }}
          </Button>
          <label v-if="project.milestones.length" class="milestone-picker">
            <span>{{ t('work.milestones') }}</span>
            <select
              :value="String(activeMilestone.id)"
              @change="activeMilestoneId = $event.target.value"
            >
              <option
                v-for="item in project.milestones"
                :key="String(item.id)"
                :value="String(item.id)"
              >
                {{ t('work.milestoneNumber', { id: String(item.id) }) }}
              </option>
            </select>
          </label>
          <p v-else>{{ t('work.noMilestones') }}</p>
        </Card>
        <p v-else-if="loading" role="status">{{ t('work.loading') }}</p>
        <p v-else-if="!readStatus">{{ t('work.selectProject') }}</p>

        <MilestoneActions
          v-if="project && activeMilestone"
          :key="String(activeMilestone.id)"
          :milestone="activeMilestone"
          :role="role"
          :accepted="project.accepted"
          :enabled="authenticated"
          :busy="busy"
          @execute="execute"
        />
      </template>
    </div>
  </div>
</template>
