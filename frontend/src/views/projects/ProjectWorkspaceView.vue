<script setup>
import DataSkeleton from '../../components/common/DataSkeleton.vue'
import { BrowserProvider, isError } from 'ethers'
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
  roleOf,
} from '../../contracts/milelock.js'
import { milestoneTerms, projectParticipants, WorkspaceInputError } from './inputs.js'
import MilestoneActions from './MilestoneActions.vue'
import TermsFields from './TermsFields.vue'
import { useDapp } from '../../composables/useDapp.js'
import WalletRecoveryDialog from '../../components/common/WalletRecoveryDialog.vue'

const { t, locale } = useI18n({ useScope: 'global' })
const {
  account,
  wallet,
  onSepolia,
  deployment,
  walletReady,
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
const role = computed(() => (project.value ? roleOf(project.value, account.value) : 'viewer'))
const canViewProfile = computed(() => role.value !== 'viewer')
const canEditProfile = computed(
  () => role.value === 'client' && walletMatchesSession.value && Boolean(sessionUser.value),
)
const activeMilestoneId = ref('')
watch(
  [projectId, () => route.query.milestone],
  ([, id]) => {
    activeMilestoneId.value = typeof id === 'string' ? id : ''
  },
  { immediate: true },
)
const activeMilestone = computed(() => {
  const milestones = project.value?.milestones ?? []
  return milestones.find(({ id }) => String(id) === activeMilestoneId.value) ?? milestones[0]
})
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
const milestoneOptions = computed(() =>
  (project.value?.milestones ?? []).map(({ id }) => ({
    label: t('work.milestoneNumber', { id: String(id) }),
    value: String(id),
  })),
)
let readVersion = 0

let transactionMessage
const profileLoading = ref(false)
let profileVersion = 0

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
  if (!canRead.value || projectId.value === null) {
    project.value = null
    return
  }

  loading.value = true
  const selected = projectId.value
  if (project.value?.id !== selected) project.value = null
  try {
    const provider = new BrowserProvider(wallet, Number(chainId), { cacheTimeout: -1 })
    const contracts = getContracts(deployment.value.contracts, provider)
    const blockTag = await provider.getBlockNumber()
    const details = await readProject(contracts, selected, blockTag)
    if (version !== readVersion) return
    project.value = details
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
  const version = ++profileVersion
  profileLoading.value = false
  profileStatus.value = ''
  if (!project.value || !deployment.value || !sessionUser.value || !canViewProfile.value) {
    resetProfile()
    return
  }
  try {
    profileLoading.value = true
    const data = await getProjectProfile(
      Number(chainId),
      deployment.value.contracts.ProjectRegistry,
      String(project.value.id),
    )
    if (version !== profileVersion) return
    profile.name = data.name ?? ''
    profile.brief = data.brief ?? ''
    profile.requirements = data.requirements ?? ''
  } catch (error) {
    if (version !== profileVersion) return
    resetProfile()
    profileStatus.value =
      error.response?.status === 401
        ? 'work.auth.required'
        : error.response?.status === 403
          ? 'work.errors.unauthorized'
          : 'work.profile.loadFailed'
  } finally {
    if (version === profileVersion) profileLoading.value = false
  }
}

watch([project, deployment, sessionUser, canViewProfile], loadProfile, { immediate: true })

async function saveProfile({ validateResult }) {
  if (validateResult !== true || !canEditProfile.value || !project.value || !deployment.value) {
    return
  }
  const version = profileVersion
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
    if (version !== profileVersion) return
    profile.name = data.name ?? ''
    profile.brief = data.brief ?? ''
    profile.requirements = data.requirements ?? ''
    MessagePlugin.success(t('work.profile.saved'))
  } catch (error) {
    if (version !== profileVersion) return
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
    <t-title level="h1">{{
      t(route.name === 'project-new' ? 'work.createProject' : 'work.title')
    }}</t-title>
    <t-paragraph v-if="route.name !== 'project-new'">{{ t('work.description') }}</t-paragraph>
  </section>
  <WalletRecoveryDialog v-model="recoveryVisible" />
  <div class="workspace-layout">
    <div class="workspace-detail">
      <div v-if="walletIssue" class="wallet-recovery" role="status">
        <span>{{ t('wallet.recovery.' + walletIssue) }}</span>
        <t-button size="small" variant="outline" @click="recoveryVisible = true">
          {{ t('wallet.recovery.open') }}
        </t-button>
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

      <DataSkeleton v-if="loadingDeployment || !walletReady || (loading && !project)" /><template
        v-else-if="canRead"
      >
        <t-card
          v-if="walletMatchesSession && route.name === 'project-new'"
          class="create-project-card"
        >
          <t-form
            :label-width="locale === 'en' ? 112 : 80"
            :data="newProject"
            @submit="createProject"
          >
            <t-row :gutter="24">
              <t-col v-for="field in ['freelancer', 'arbitrator']" :key="field" :span="12" :md="6">
                <t-form-item :label="t('work.roles.' + field)" :name="field" :rules="requiredRule">
                  <t-input v-model="newProject[field]" autocomplete="off" placeholder="0x…" />
                </t-form-item>
              </t-col>
            </t-row>
            <t-form-item>
              <t-space break-line>
                <t-button type="submit" :disabled="busy">{{ t('work.createProject') }}</t-button>
                <t-button variant="outline" @click="router.push({ name: 'projects' })">
                  {{ t('dashboard.cancel') }}
                </t-button>
              </t-space>
            </t-form-item>
          </t-form>
        </t-card>
        <t-card
          v-if="project"
          class="numeric-title"
          :title="t('work.projectNumber', { id: String(project.id) })"
        >
          <template #actions>
            <t-button size="small" variant="outline" :loading="loading" @click="refresh">
              {{ t('status.retry') }}
            </t-button>
          </template>
          <p>
            <t-tag theme="primary" variant="light">{{ t('work.roles.' + role) }}</t-tag>
            {{ t(project.accepted ? 'work.accepted' : 'work.awaitingAcceptance') }}
          </p>
          <t-descriptions :column="1" layout="vertical">
            <t-descriptions-item
              v-for="key in ['client', 'freelancer', 'arbitrator']"
              :key="key"
              :label="t('work.roles.' + key)"
              ><span class="wallet-address">{{ project[key] }}</span></t-descriptions-item
            >
          </t-descriptions>
          <DataSkeleton v-if="profileLoading" />
          <t-form
            v-else-if="canViewProfile && sessionUser"
            class="workspace-form"
            :data="profile"
            @submit="saveProfile"
          >
            <h3>{{ t('work.profile.title') }}</h3>
            <p class="input-hint">{{ t('work.profile.hint') }}</p>
            <t-form-item :label="t('work.profile.name')" name="name">
              <t-input v-model="profile.name" :readonly="!canEditProfile" maxlength="120" />
            </t-form-item>
            <t-form-item :label="t('work.profile.brief')" name="brief">
              <t-textarea
                v-model="profile.brief"
                :readonly="!canEditProfile"
                :autosize="{ minRows: 2, maxRows: 6 }"
                maxlength="8000"
              />
            </t-form-item>
            <t-form-item :label="t('work.profile.requirements')" name="requirements">
              <t-textarea
                v-model="profile.requirements"
                :readonly="!canEditProfile"
                :autosize="{ minRows: 3, maxRows: 8 }"
                maxlength="16000"
              />
            </t-form-item>
            <t-button v-if="canEditProfile" type="submit" :loading="profileSaving">
              {{ t('work.profile.save') }}
            </t-button>
            <p v-else class="input-hint">{{ t('work.profile.readOnly') }}</p>
          </t-form>
          <t-form
            v-if="walletMatchesSession && role === 'client' && !project.accepted"
            class="workspace-form"
            :data="terms"
            @submit="addMilestone"
          >
            <h3>{{ t('work.addMilestone') }}</h3>
            <TermsFields v-model="terms" />
            <p class="input-hint">{{ t('work.hashNote') }}</p>
            <t-button type="submit" :disabled="busy">{{ t('work.addMilestone') }}</t-button>
          </t-form>
          <t-button
            v-if="walletMatchesSession && role === 'freelancer' && !project.accepted"
            :disabled="busy || !project.milestoneCount"
            @click="
              execute(({ registry }) => registry.acceptProject(project.id, project.milestoneCount))
            "
          >
            {{ t('work.acceptProject') }}
          </t-button>
          <div v-if="project.milestones.length" class="milestone-picker">
            <span>{{ t('work.milestones') }}</span>
            <t-select
              :value="String(activeMilestone.id)"
              :options="milestoneOptions"
              :aria-label="t('work.milestones')"
              @change="activeMilestoneId = $event"
            />
          </div>
          <t-empty v-else size="small" :title="t('work.noMilestones')" />
        </t-card>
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
.create-project-card {
  width: 100%;
  max-width: 72rem;
  box-sizing: border-box;
}
.workspace-layout {
  padding-bottom: 2rem;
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
.milestone-picker {
  margin-top: 1rem;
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
