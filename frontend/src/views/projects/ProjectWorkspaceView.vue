<script setup>
import { BrowserProvider, formatEther, isError } from 'ethers'
import {
  Button,
  Card,
  Form,
  FormItem,
  Input,
  MessagePlugin,
  Paragraph,
  Select,
  Tag,
  Textarea,
  Title,
} from 'tdesign-vue-next'
import { computed, reactive, ref, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { getProjectProfile, saveProjectProfile } from '../../api/projects.js'
import { sessionUser } from '../../api/session.js'
import {
  chainId,
  createdProjectId,
  explorer,
  getContracts,
  projectIdOf,
  readProject,
  readRecentProjects,
  roleOf,
} from '../../contracts/milelock.js'
import { milestoneTerms, projectParticipants, WorkspaceInputError } from './inputs.js'
import MilestoneActions from './MilestoneActions.vue'
import TermsFields from './TermsFields.vue'
import { useDapp } from '../../composables/useDapp.js'
import WalletRecoveryDialog from '../../components/common/WalletRecoveryDialog.vue'

const { t } = useI18n({ useScope: 'global' })
const {
  account,
  wallet,
  onSepolia,
  deployment,
  loadingDeployment,
  walletMatchesSession,
  walletIssue,
} = useDapp()
const recoveryVisible = ref(false)
const route = useRoute()
const router = useRouter()

const canRead = computed(() => Boolean(account.value && onSepolia.value && deployment.value))
const projectId = computed(() => projectIdOf(route.params.id ?? route.query.project))
const project = shallowRef(null)
const recent = shallowRef([])
const credits = ref(0n)
const role = computed(() => (project.value ? roleOf(project.value, account.value) : 'viewer'))
const canViewProfile = computed(() => role.value !== 'viewer')
const canEditProfile = computed(
  () => role.value === 'client' && walletMatchesSession.value && Boolean(sessionUser.value),
)
const activeMilestoneId = ref('')
const activeMilestone = computed(() => {
  const milestones = project.value?.milestones ?? []
  return milestones.find(({ id }) => String(id) === activeMilestoneId.value) ?? milestones[0]
})
const searchForm = reactive({ id: '' })
const newProject = reactive({ freelancer: '', arbitrator: '' })
const terms = ref({ amount: '', dueAt: '', scope: '' })
const profile = reactive({ name: '', brief: '', requirements: '' })
const profileStatus = ref('')
const profileSaving = ref(false)
const readStatus = ref('')
const loading = ref(false)
const busy = ref(false)
const transaction = ref({ key: '', hash: '' })
const requiredRule = computed(() => [{ required: true, message: t('form.required') }])
const transactionTheme = computed(() => {
  if (transaction.value.key === 'work.tx.confirmed') return 'success'
  if (
    transaction.value.key === 'work.tx.declined' ||
    transaction.value.key === 'work.tx.cancelled'
  ) {
    return 'warning'
  }
  if (transaction.value.key === 'work.tx.pending') return 'loading'
  if (transaction.value.key.startsWith('work.errors.')) return 'error'
  return 'info'
})
const projectSearchRules = computed(() => ({
  id: [
    { required: true, message: t('work.errors.projectId') },
    { pattern: /^[1-9][0-9]*$/, message: t('work.errors.projectId') },
  ],
}))
const milestoneOptions = computed(() =>
  (project.value?.milestones ?? []).map(({ id }) => ({
    label: t('work.milestoneNumber', { id: String(id) }),
    value: String(id),
  })),
)
let readVersion = 0

let transactionMessage
let projectLoadingMessage

watch(
  transaction,
  ({ key }) => {
    if (!key) return
    if (transactionMessage) MessagePlugin.close(transactionMessage)
    const duration = transactionTheme.value === 'loading' ? 0 : 5000
    transactionMessage = MessagePlugin[transactionTheme.value](t(key), duration)
  },
  { deep: true },
)

watch(readStatus, (key) => {
  if (key) MessagePlugin.error(t(key))
})

watch(loading, (isLoading) => {
  if (isLoading) {
    projectLoadingMessage = MessagePlugin.loading(t('work.loading'), 0)
  } else if (projectLoadingMessage) {
    MessagePlugin.close(projectLoadingMessage)
    projectLoadingMessage = undefined
  }
})

watch([loadingDeployment, deployment], ([isLoading, manifest]) => {
  if (!isLoading && !manifest) MessagePlugin.warning(t('work.noDeployment'))
})

watch(
  walletIssue,
  (issue, previous) => {
    if (issue && !previous) recoveryVisible.value = true
  },
  { immediate: true },
)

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
    if (projectId.value !== null && !project.value) readStatus.value = 'work.errors.projectMissing'
  } catch {
    if (version === readVersion) readStatus.value = 'work.errors.read'
  } finally {
    if (version === readVersion) loading.value = false
  }
}

watch([canRead, account, projectId], refresh, { immediate: true })

watch(profileStatus, (key) => {
  if (key) MessagePlugin.error(t(key))
})

function resetProfile() {
  profile.name = ''
  profile.brief = ''
  profile.requirements = ''
  profileStatus.value = ''
}

async function loadProfile() {
  profileStatus.value = ''
  if (!project.value || !deployment.value || !sessionUser.value || !canViewProfile.value) {
    resetProfile()
    return
  }
  try {
    const data = await getProjectProfile(
      Number(chainId),
      deployment.value.contracts.ProjectRegistry,
      String(project.value.id),
    )
    profile.name = data.name ?? ''
    profile.brief = data.brief ?? ''
    profile.requirements = data.requirements ?? ''
  } catch (error) {
    resetProfile()
    profileStatus.value =
      error.response?.status === 401
        ? 'work.auth.required'
        : error.response?.status === 403
          ? 'work.errors.unauthorized'
          : 'work.profile.loadFailed'
  }
}

watch([project, deployment, sessionUser, canViewProfile], loadProfile, { immediate: true })

async function saveProfile({ validateResult }) {
  if (validateResult !== true || !canEditProfile.value || !project.value || !deployment.value) {
    return
  }
  profileSaving.value = true
  profileStatus.value = ''
  try {
    const data = await saveProjectProfile(
      Number(chainId),
      deployment.value.contracts.ProjectRegistry,
      String(project.value.id),
      {
        name: profile.name,
        brief: profile.brief,
        requirements: profile.requirements,
      },
    )
    profile.name = data.name ?? ''
    profile.brief = data.brief ?? ''
    profile.requirements = data.requirements ?? ''
    MessagePlugin.success(t('work.profile.saved'))
  } catch (error) {
    profileStatus.value =
      error.response?.status === 403
        ? 'work.errors.unauthorized'
        : error.response?.status === 401
          ? 'work.auth.required'
          : 'work.profile.saveFailed'
  } finally {
    profileSaving.value = false
  }
}

async function openProject(id) {
  const value = projectIdOf(String(id).trim())
  if (value === null) {
    readStatus.value = 'work.errors.projectId'
    return
  }
  await router.push({ name: 'project-detail', params: { id: String(value) } })
}

function submitProjectSearch({ validateResult }) {
  if (validateResult !== true) return
  return openProject(searchForm.id)
}

async function execute(operation, options = {}) {
  if (busy.value) return
  if (walletIssue.value) {
    recoveryVisible.value = true
    return
  }
  if (!canRead.value || !walletMatchesSession.value) return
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

function createProject({ validateResult }) {
  if (validateResult !== true) return
  return execute(
    ({ registry }) =>
      registry.createProject(
        ...projectParticipants(account.value, newProject.freelancer, newProject.arbitrator),
      ),
    { created: true },
  )
}

function addMilestone({ validateResult }) {
  if (validateResult !== true) return
  return execute(({ registry }) =>
    registry.addMilestone(project.value.id, ...milestoneTerms(terms.value)),
  )
}
</script>

<template>
  <section class="intro workspace-intro">
    <Title level="h1">{{
      t(route.name === 'project-new' ? 'work.createProject' : 'work.title')
    }}</Title>
    <Paragraph>{{ t('work.description') }}</Paragraph>
  </section>
  <WalletRecoveryDialog v-model="recoveryVisible" />
  <div class="workspace-layout" :class="{ 'workspace-layout--single': !canRead }">
    <aside v-if="canRead" class="workspace-sidebar">
      <Card :title="t('work.balances')">
        <p>{{ t('work.withdrawable', { amount: formatEther(credits) }) }}</p>
        <Button
          :disabled="busy || credits === 0n || !walletMatchesSession"
          @click="execute(({ escrow }) => escrow.withdraw())"
        >
          {{ t('work.withdraw') }}
        </Button>
      </Card>
      <Card :title="t('work.projects')">
        <Form
          class="workspace-form"
          :data="searchForm"
          :rules="projectSearchRules"
          @submit="submitProjectSearch"
        >
          <FormItem :label="t('work.projectId')" name="id">
            <Input v-model="searchForm.id" maxlength="78" :input-props="{ inputmode: 'numeric' }" />
          </FormItem>
          <Button type="submit" variant="outline">{{ t('work.open') }}</Button>
        </Form>
        <ul v-if="recent.length" class="project-list">
          <li v-for="item in recent" :key="String(item.id)">
            <RouterLink :to="{ name: 'project-detail', params: { id: String(item.id) } }">
              {{ t('work.projectNumber', { id: String(item.id) }) }}
              <span>{{ t('work.roles.' + roleOf(item, account)) }}</span>
            </RouterLink>
          </li>
        </ul>
      </Card>
    </aside>

    <div class="workspace-detail">
      <div v-if="walletIssue" class="wallet-recovery" role="status">
        <span>{{ t('wallet.recovery.' + walletIssue) }}</span>
        <Button size="small" variant="outline" @click="recoveryVisible = true">
          {{ t('wallet.recovery.open') }}
        </Button>
      </div>
      <p v-else-if="!loadingDeployment && !deployment">{{ t('work.noDeployment') }}</p>
      <a
        v-if="transaction.hash"
        class="transaction-link"
        :href="explorer + '/tx/' + transaction.hash"
        target="_blank"
        rel="noopener noreferrer"
      >
        {{ t('work.tx.explorer') }}
      </a>

      <template v-if="canRead">
        <Card
          v-if="walletMatchesSession && route.name === 'project-new'"
          :title="t('work.createProject')"
        >
          <Form class="workspace-form" :data="newProject" @submit="createProject">
            <div class="form-columns">
              <FormItem :label="t('work.roles.freelancer')" name="freelancer" :rules="requiredRule">
                <Input v-model="newProject.freelancer" autocomplete="off" placeholder="0x…" />
              </FormItem>
              <FormItem :label="t('work.roles.arbitrator')" name="arbitrator" :rules="requiredRule">
                <Input v-model="newProject.arbitrator" autocomplete="off" placeholder="0x…" />
              </FormItem>
            </div>
            <Button type="submit" :disabled="busy">{{ t('work.createProject') }}</Button>
          </Form>
        </Card>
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
          <Form
            v-if="canViewProfile && sessionUser"
            class="workspace-form"
            :data="profile"
            @submit="saveProfile"
          >
            <h3>{{ t('work.profile.title') }}</h3>
            <p class="input-hint">{{ t('work.profile.hint') }}</p>
            <FormItem :label="t('work.profile.name')" name="name">
              <Input v-model="profile.name" :readonly="!canEditProfile" maxlength="120" />
            </FormItem>
            <FormItem :label="t('work.profile.brief')" name="brief">
              <Textarea
                v-model="profile.brief"
                :readonly="!canEditProfile"
                :autosize="{ minRows: 2, maxRows: 6 }"
                maxlength="8000"
              />
            </FormItem>
            <FormItem :label="t('work.profile.requirements')" name="requirements">
              <Textarea
                v-model="profile.requirements"
                :readonly="!canEditProfile"
                :autosize="{ minRows: 3, maxRows: 8 }"
                maxlength="16000"
              />
            </FormItem>
            <Button v-if="canEditProfile" type="submit" :loading="profileSaving">
              {{ t('work.profile.save') }}
            </Button>
            <p v-else class="input-hint">{{ t('work.profile.readOnly') }}</p>
          </Form>
          <Form
            v-if="walletMatchesSession && role === 'client' && !project.accepted"
            class="workspace-form"
            :data="terms"
            @submit="addMilestone"
          >
            <h3>{{ t('work.addMilestone') }}</h3>
            <TermsFields v-model="terms" />
            <p class="input-hint">{{ t('work.hashNote') }}</p>
            <Button type="submit" :disabled="busy">{{ t('work.addMilestone') }}</Button>
          </Form>
          <Button
            v-if="walletMatchesSession && role === 'freelancer' && !project.accepted"
            :disabled="busy || !project.milestoneCount"
            @click="
              execute(({ registry }) => registry.acceptProject(project.id, project.milestoneCount))
            "
          >
            {{ t('work.acceptProject') }}
          </Button>
          <div v-if="project.milestones.length" class="milestone-picker">
            <span>{{ t('work.milestones') }}</span>
            <Select
              :value="String(activeMilestone.id)"
              :options="milestoneOptions"
              :aria-label="t('work.milestones')"
              @change="activeMilestoneId = $event"
            />
          </div>
          <p v-else>{{ t('work.noMilestones') }}</p>
        </Card>
        <p v-else-if="route.name !== 'project-new' && !loading && !readStatus">
          {{ t('work.selectProject') }}
        </p>

        <MilestoneActions
          v-if="project && activeMilestone"
          :key="String(activeMilestone.id)"
          :milestone="activeMilestone"
          :role="role"
          :accepted="project.accepted"
          :enabled="walletMatchesSession"
          :busy="busy"
          @execute="execute"
        />
      </template>
    </div>
  </div>
</template>

<style scoped>
.workspace-layout {
  display: grid;
  grid-template-columns: minmax(15rem, 19rem) minmax(0, 1fr);
  align-items: start;
  gap: 1rem;
  padding-bottom: 2rem;
}
.workspace-layout.workspace-layout--single {
  grid-template-columns: minmax(0, 1fr);
}
.wallet-recovery {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  color: var(--td-text-color-primary);
  background: var(--td-warning-color-light);
  border-radius: var(--td-radius-default);
}
.workspace-sidebar,
.workspace-detail,
.workspace-layout :deep(.workspace-form) {
  display: grid;
  gap: 1rem;
  min-width: 0;
}
.workspace-layout :deep(.workspace-form) {
  margin-block: 0.75rem;
}
.workspace-layout :deep(.workspace-form .t-form__item),
.milestone-picker {
  display: grid;
  gap: 0.35rem;
  min-width: 0;
}
.workspace-layout :deep(.workspace-form .t-input),
.workspace-layout :deep(.workspace-form .t-textarea),
.workspace-layout :deep(.workspace-form .t-date-picker),
.workspace-layout :deep(.workspace-form .t-select),
.workspace-layout :deep(.milestone-picker .t-select) {
  width: 100%;
  min-width: 0;
}
.workspace-layout :deep(.workspace-form .t-button) {
  justify-self: start;
}
.workspace-layout :deep(.workspace-form h3),
.workspace-layout :deep(.input-hint) {
  margin: 0;
}
.workspace-layout :deep(.form-columns) {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
}
.workspace-layout :deep(.workspace-actions) {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
}
.workspace-layout :deep(.input-hint) {
  font-size: 0.875rem;
  color: var(--td-text-color-secondary);
}
.transaction-link {
  display: inline-block;
  margin-bottom: 0.75rem;
}
.project-list {
  list-style: none;
  padding: 0;
  margin-bottom: 0;
}
.project-list a {
  display: flex;
  justify-content: space-between;
  gap: 0.5rem;
  padding: 0.5rem 0;
}
.project-roles dd {
  margin: 0 0 0.5rem;
}
.project-roles dt {
  font-weight: 650;
}
.milestone-picker {
  margin-top: 1rem;
}

@media (max-width: 1100px) {
  .workspace-layout {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 44rem) {
  .workspace-layout :deep(.form-columns) {
    grid-template-columns: minmax(0, 1fr);
  }
}

.workspace-intro {
  margin-block: 2.5rem 2rem;
}

.wallet-address {
  overflow-wrap: anywhere;
  font-family: monospace;
}
</style>
