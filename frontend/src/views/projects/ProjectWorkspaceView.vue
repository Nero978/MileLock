<script setup>
import { projectTabs, projectLocation } from '@/utils/projectTabs.js'
import ExplorerLink from '@/components/common/ExplorerLink.vue'
import { useSubmission, dialogLock } from '@/composables/useSubmission.js'
import {
  broadcast,
  belongsTo,
  loadPending,
  pendingKey,
  resolveReceipt,
} from '@/utils/pendingContent.js'
import ProjectStatusTag from '@/components/common/ProjectStatusTag.vue'
import { projectStatus } from '@/utils/projectStatus.js'
import { useSidebarStore } from '@/stores/sidebar.js'
import UserAvatar from '@/components/common/UserAvatar.vue'
import UserSelectInput from '@/components/common/UserSelectInput.vue'
import PageHeader from '@/components/common/PageHeader.vue'
import UserIdentity from '@/components/common/UserIdentity.vue'
import ProjectTitle from '@/components/common/ProjectTitle.vue'
import { formatEther, BrowserProvider, isError, isAddress, ZeroAddress } from 'ethers'
import { InfoCircleIcon, JumpIcon, MoreIcon, RefreshIcon } from 'tdesign-icons-vue-next'
import { computed, h, reactive, ref, shallowReactive, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { getProjectProfile, saveProjectProfile } from '@/api/projects.js'
import { sessionUser } from '@/api/session.js'
import {
  chainId,
  createdProjectId,
  explorerUrl,
  getContracts,
  projectIdOf,
  readProject,
  roleOf,
  states,
} from '@/contracts/milelock.js'
import { prepareActivity } from '@/utils/activity.js'
import { emptyTerms, prepareTerms, resolveTerms } from '@/utils/terms.js'
import { createContentDraft, confirmContentVersion, listTerms } from '@/api/content.js'
import { projectParticipants, WorkspaceInputError } from '@/utils/inputs.js'
import MilestoneActions from './MilestoneActions.vue'
import ProjectTimeline from './ProjectTimeline.vue'
import { formatUnixSeconds } from '@/utils/dateTime.js'
import TermsFields from './TermsFields.vue'
import { useDapp } from '@/composables/useDapp.js'
import WalletRecoveryDialog from '@/components/common/WalletRecoveryDialog.vue'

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
const canViewProfile = computed(() => walletMatchesSession.value && role.value !== 'viewer')
const canEditProfile = computed(
  () => role.value === 'client' && walletMatchesSession.value && Boolean(sessionUser.value),
)
const detail = ref(null)
const selection = computed(() =>
  projectTabs(route, canViewProfile.value, router.options.history.state),
)
const tab = computed(() => selection.value.project)
function navigateProject(project, milestone, section) {
  return router.replace(projectLocation(route.params.id, project, milestone, section, route.query))
}
const milestoneTab = computed({
  get: () => selection.value.milestone,
  set: (section) => {
    if (!busy.value && route.params.milestone)
      navigateProject(tab.value, route.params.milestone, section)
  },
})
function changeTab(section) {
  if (!profileSaving.value && !busy.value) navigateProject(section)
}
const activeMilestone = computed(() =>
  project.value?.milestones.find(({ id }) => String(id) === route.params.milestone),
)
// The list and the drawer share verified terms for this project snapshot.
const milestoneTerms = shallowReactive(new Map())
watch([project, account, deployment, canViewProfile], () => milestoneTerms.clear())
watch(
  [
    project,
    account,
    deployment,
    canViewProfile,
    tab,
    () => (tab.value === 'timeline' ? activeMilestone.value : null),
  ],
  async ([current, , manifest, allowed, section, selected], _, onCleanup) => {
    if (!current || !allowed || !manifest || (section !== 'milestones' && !selected)) return
    let stale = false
    onCleanup(() => {
      stale = true
    })
    const queue = (selected ? [selected] : current.milestones).filter(
      (item) => !milestoneTerms.get(item.id)?.records,
    )
    async function readNext() {
      while (!stale && queue.length) {
        const index = queue.indexOf(activeMilestone.value)
        const item = queue.splice(Math.max(0, index), 1)[0]
        try {
          const bindings = await listTerms({
            chain_id: Number(chainId),
            registry: manifest.contracts.ProjectRegistry,
            project_id: String(current.id),
            milestone_id: String(item.id),
          })
          if (stale) return
          const records = resolveTerms(item, bindings)
          const creation = bindings.find(
            (row) => row.milestone_id === String(item.id) && row.proposal_id === '0',
          )
          const hash = creation?.content?.tx_hash
          const creationHash =
            records.versions.get(1n)?.status === 'verified' && /^0x[0-9a-f]{64}$/i.test(hash)
              ? hash
              : null
          milestoneTerms.set(item.id, { records, creationHash })
        } catch {
          if (!stale) milestoneTerms.set(item.id, { failed: true })
        }
      }
    }
    await Promise.all(Array.from({ length: 3 }, readNext))
  },
  { immediate: true },
)
async function openDetails(id) {
  // Newly indexed events can arrive after the project snapshot was loaded.
  if (!project.value?.milestones.some((item) => String(item.id) === String(id))) {
    const current = projectId.value
    await refresh()
    if (projectId.value !== current) return
    if (!project.value?.milestones.some((item) => String(item.id) === String(id))) {
      if (!readStatus.value) MessagePlugin.warning(t('work.errors.read'))
      return
    }
  }
  return navigateProject(tab.value, id)
}
function closeDetails() {
  return navigateProject(tab.value)
}
const newProject = reactive({ freelancer: '', arbitrator: '' })
const terms = ref(emptyTerms())
const drawerOpen = ref(false)
const milestoneForm = ref(null)
const canAddMilestone = computed(
  () =>
    tab.value === 'milestones' && canEditProfile.value && project.value && !project.value.accepted,
)
function closeMilestone() {
  drawerOpen.value = false
  terms.value = emptyTerms()
}
watch([projectId, account, canAddMilestone], closeMilestone)
const retrying = ref(null)
const pending = shallowRef([])
function savePending(item, remove = false) {
  const key = pendingKey(item)
  const rest = pending.value.filter((entry) => pendingKey(entry) !== key)
  pending.value = remove ? rest : [...rest, item]
  try {
    if (remove) localStorage.removeItem(key)
    else localStorage.setItem(key, JSON.stringify(item))
    return true
  } catch {
    return false
  }
}
try {
  pending.value = loadPending(localStorage)
  const legacy = JSON.parse(sessionStorage.getItem('milelock.pendingTerms'))
  if (Array.isArray(legacy)) {
    let migrated = true
    for (const item of legacy) {
      if (
        item?.request?.tx_hash &&
        item.author &&
        !pending.value.some((entry) => pendingKey(entry) === pendingKey(item))
      ) {
        if (!savePending(item)) migrated = false
      }
    }
    if (migrated) sessionStorage.removeItem('milelock.pendingTerms')
  }
} catch {
  /* Memory-only fallback when storage is disabled. */
}

const pendingHere = computed(() =>
  canRead.value && walletMatchesSession.value
    ? pending.value.filter((item) =>
        belongsTo(
          item,
          chainId,
          account.value,
          deployment.value.contracts.ProjectRegistry,
          projectId.value,
        ),
      )
    : [],
)
async function syncContent(item, knownReceipt, silent = false) {
  if (retrying.value || !pendingHere.value.includes(item)) return
  retrying.value = item.id
  try {
    const receipt =
      knownReceipt ??
      (await resolveReceipt(
        new BrowserProvider(wallet, Number(chainId), { cacheTimeout: -1 }),
        item,
      ))
    if (!receipt || !pendingHere.value.includes(item)) return
    if (receipt.cancelled || receipt.status === 0) {
      savePending(item, true)
      transaction.value = {
        key: receipt.cancelled ? 'work.tx.cancelled' : 'work.errors.transaction',
        hash: receipt.hash ?? item.request.tx_hash,
      }
      return
    }
    if (receipt.status !== 1) return
    if (receipt.hash !== item.request.tx_hash) {
      item.request.tx_hash = receipt.hash
      savePending(item)
    }
    transaction.value = { key: 'work.tx.confirmed', hash: receipt.hash }
    await confirmContentVersion(item.id, item.request)
    savePending(item, true)
    return true
  } catch {
    if (!silent) MessagePlugin.warning(t('terms.retry'))
  } finally {
    retrying.value = null
  }
}

const profile = reactive({ name: '', brief: '', requirements: '' })
const participants = shallowRef({})
const profileStatus = ref('')
const { busy: profileSaving, run: submitProfile } = useSubmission()
const readStatus = ref('')
const loading = ref(false)
const { active: activeAction, busy, run: submitTransaction } = useSubmission()
const transaction = ref({ key: '', hash: '', persistent: false })
const transactionTheme = computed(() => {
  if (transaction.value.key === 'work.tx.confirmed') return 'success'
  if (
    transaction.value.key === 'work.tx.declined' ||
    transaction.value.key === 'work.tx.cancelled'
  ) {
    return 'warning'
  }
  if (transaction.value.key === 'work.tx.pending') return 'loading'
  if (
    transaction.value.key.startsWith('work.errors.') ||
    transaction.value.key.startsWith('terms.')
  )
    return 'error'
  return 'info'
})
const milestoneColumns = computed(() => [
  { colKey: 'id', title: t('work.milestones'), width: 108 },
  { colKey: 'name', title: t('terms.name'), minWidth: 155 },
  { colKey: 'state', title: t('dashboard.status'), minWidth: 124 },
  { colKey: 'amount', title: t('work.amount'), minWidth: 155 },
  { colKey: 'dueAt', title: t('work.deadline'), minWidth: 175 },
])
const editing = ref(false)
const savedProfile = ref({})
const projectActions = computed(() => [
  {
    value: 'refresh',
    content: t('ui.refresh'),
    prefixIcon: () => h(RefreshIcon),
    disabled: editing.value || loading.value,
  },
  {
    value: 'explore',
    content: t('ui.explore'),
    prefixIcon: () => h(JumpIcon),
  },
])
function cancelEdit() {
  profileStatus.value = ''
  Object.assign(profile, savedProfile.value)
  editing.value = false
}
const sidebar = useSidebarStore()
const review = ref(null)
watch([account, walletMatchesSession, canRead, () => route.name], () => {
  review.value = null
})
const participantRules = computed(() => [
  { required: true, trigger: 'submit', message: t('form.required') },
  {
    trigger: 'submit',
    validator: (value) => isAddress(value.trim()) && value.trim() !== ZeroAddress,
    message: t('work.errors.address'),
  },
  {
    trigger: 'submit',
    validator: (value) =>
      account.value.toLowerCase() !== value.trim().toLowerCase() &&
      newProject.freelancer.trim().toLowerCase() !== newProject.arbitrator.trim().toLowerCase(),
    message: t('work.errors.participants'),
  },
])
let readVersion = 0

let transactionMessage
const profileLoading = ref(false)
let profileVersion = 0

watch(
  transaction,
  ({ key, hash, persistent }) => {
    if (transactionMessage) {
      MessagePlugin.close(transactionMessage)
      transactionMessage = undefined
    }
    if (!key || hash) return
    const duration = persistent ? 0 : 5000
    transactionMessage = MessagePlugin[transactionTheme.value](t(key), duration)
  },
  { deep: true },
)

watch(readStatus, (key) => {
  if (key) MessagePlugin.error(t(key))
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

function resetProfile() {
  savedProfile.value = {}
  participants.value = {}
  profile.name = ''
  profile.brief = ''
  profile.requirements = ''
  profileStatus.value = ''
}

function projectAction({ value }) {
  if (value === 'refresh') return refresh()
  if (value === 'explore')
    return window.open(
      explorerUrl(deployment.value.contracts.ProjectRegistry, true, true),
      '_blank',
      'noopener,noreferrer',
    )
}

async function loadProfile() {
  editing.value = false
  const version = ++profileVersion
  profileLoading.value = false
  profileStatus.value = ''
  if (!project.value || !deployment.value || !sessionUser.value) {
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
    participants.value = data.participants ?? {}
    savedProfile.value = { ...profile }
    editing.value = false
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
  return submitProfile('profile', () => persistProfile(version))
}

async function persistProfile(version) {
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
    savedProfile.value = { ...profile }
    editing.value = false
    MessagePlugin.success(t('work.profile.saved'))
  } catch (error) {
    if (version !== profileVersion) return
    const key =
      error.response?.status === 403
        ? 'work.errors.unauthorized'
        : error.response?.status === 401
          ? 'work.auth.required'
          : 'work.profile.saveFailed'
    MessagePlugin.error(t(key))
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
  if (busy.value || retrying.value) return
  if (
    (options.terms || options.activity) &&
    pendingHere.value.some(
      (item) =>
        !item.kind ||
        (item.kind ===
          (options.activity?.kind ?? (options.milestone ? 'change_order' : 'milestone_terms')) &&
          item.mid === String(options.milestone?.id ?? '')),
    )
  ) {
    MessagePlugin.warning(t('terms.retry'))
    return
  }
  if (walletIssue.value) {
    recoveryVisible.value = true
    return
  }
  if (!canRead.value || !walletMatchesSession.value) return
  const action =
    options.action ??
    options.activity?.kind ??
    (options.created ? 'create' : options.promptMilestone ? 'milestone' : 'change_order')
  return submitTransaction(action, () => sendTransaction(operation, options))
}

async function sendTransaction(operation, options) {
  transaction.value = {
    key: options.promptMilestone ? 'work.tx.confirmMilestone' : 'work.tx.sign',
    hash: '',
    persistent: Boolean(options.promptMilestone),
  }
  try {
    const provider = new BrowserProvider(wallet, Number(chainId), { cacheTimeout: -1 })
    await provider.getNetwork()
    const signer = await provider.getSigner(account.value)
    const contracts = getContracts(deployment.value.contracts, signer)
    let sync
    if (options.terms || options.activity) {
      const action = options.activity
      const { kind, fields, args } = action ?? prepareTerms(options.terms, options.milestone)
      const contract = action
        ? contracts[action.target]
        : options.milestone
          ? contracts.changes
          : contracts.registry
      const context = { chain_id: Number(chainId), contract_address: contract.target }
      const draft = await createContentDraft({
        ...context,
        kind,
        fields,
        subject_key: kind + ':' + crypto.randomUUID(),
      }).catch(() => {
        throw new WorkspaceInputError('terms.draft')
      })
      if (
        draft.created_by.toLowerCase() !== signer.address.toLowerCase() ||
        !walletMatchesSession.value ||
        account.value.toLowerCase() !== signer.address.toLowerCase() ||
        options.projectId !== projectId.value
      )
        throw new WorkspaceInputError('work.errors.unauthorized')
      if (draft.content_hash !== (action?.digest ?? args[2]))
        throw new WorkspaceInputError('terms.mismatch')
      sync = {
        id: draft.id,
        kind,
        mid: String(options.milestone?.id ?? ''),
        author: account.value,
        request: {
          ...context,
          [action ? 'activity' : 'terms']: {
            registry: contracts.registry.target,
            project_id: String(options.projectId),
            ...(action ? { milestone_id: String(options.milestone.id) } : {}),
          },
        },
      }
      operation = () =>
        action
          ? contract[action.method](...args)
          : options.milestone
            ? contract.propose(options.milestone.id, ...args)
            : contract.addMilestone(options.projectId, ...args)
    }
    const start = sync ? await provider.getBlockNumber() : null
    const sent = await operation(contracts)
    if (sync) {
      sync = broadcast(sync, sent, start)
      if (!savePending(sync)) MessagePlugin.warning(t('terms.storage'))
    }
    transaction.value = { key: 'work.tx.pending', hash: sent.hash }
    let receipt
    try {
      receipt = await sent.wait(1, sync ? 120000 : 0)
    } catch (error) {
      if (
        sync &&
        (error.receipt?.status === 0 || (isError(error, 'TRANSACTION_REPLACED') && error.cancelled))
      )
        savePending(sync, true)
      if (sync && isError(error, 'TIMEOUT')) {
        if (options.promptMilestone) closeMilestone()
        return
      }
      if (!isError(error, 'TRANSACTION_REPLACED') || error.cancelled) throw error
      receipt = error.receipt
    }

    transaction.value = { key: 'work.tx.confirmed', hash: receipt.hash }
    if (sync) {
      await syncContent(sync, receipt)
      if (!options.milestone && projectId.value === options.projectId) closeMilestone()
    }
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
  }
}

watch(
  [account, walletMatchesSession, canRead, projectId, deployment],
  (_, __, cleanup) => {
    if (!canRead.value || !walletMatchesSession.value) return
    let stopped = false
    async function retry() {
      for (const item of pendingHere.value) {
        if (stopped || busy.value || retrying.value) return
        if ((await syncContent(item, null, true)) && !stopped) await refresh()
      }
    }
    const timer = setInterval(retry, 15000)
    cleanup(() => {
      stopped = true
      clearInterval(timer)
    })
    void retry()
  },
  { immediate: true },
)

function createProject({ validateResult }) {
  if (busy.value || review.value) return
  if (validateResult !== true) return
  try {
    review.value = projectParticipants(account.value, newProject.freelancer, newProject.arbitrator)
  } catch (error) {
    if (error instanceof WorkspaceInputError) MessagePlugin.warning(t(error.message))
    else throw error
  }
}
async function confirmCreate() {
  const participants = review.value
  if (!participants || busy.value) return
  await execute(({ registry }) => registry.createProject(...participants), { created: true })
  if (review.value === participants) review.value = null
}

function saveActivity(kind, form, milestone, open) {
  try {
    const payload = kind === 'delivery' ? { ...form, submissionId: crypto.randomUUID() } : form
    const activity = prepareActivity(kind, payload, milestone, open)
    return execute(null, { activity, projectId: milestone.projectId, milestone })
  } catch (error) {
    if (error instanceof WorkspaceInputError) MessagePlugin.warning(t(error.message))
    else throw error
  }
}

function addMilestone({ validateResult }) {
  if (validateResult !== true || !canAddMilestone.value || !drawerOpen.value || busy.value) return
  return saveTerms(terms.value, undefined, true)
}
function saveTerms(form, milestone, promptMilestone = false) {
  return execute(null, {
    terms: { ...form },
    projectId: project.value.id,
    milestone,
    promptMilestone,
  })
}
</script>

<template>
  <PageHeader :title="t(route.name === 'project-new' ? 'work.createProject' : 'work.title')" />
  <WalletRecoveryDialog v-model="recoveryVisible" />
  <div class="workspace-layout">
    <div class="workspace-detail feedback-stack">
      <div v-if="walletIssue" class="wallet-recovery" role="status">
        <span>{{ t('wallet.recovery.' + walletIssue) }}</span>
        <t-button size="small" variant="outline" @click="recoveryVisible = true">
          {{ t('wallet.recovery.open') }}
        </t-button>
      </div>
      <p v-else-if="!loadingDeployment && !deployment">{{ t('work.noDeployment') }}</p>
      <t-alert
        v-if="transaction.hash"
        :key="transaction.hash + transaction.key"
        :theme="transactionTheme === 'loading' ? 'info' : transactionTheme"
        :close-btn="true"
        role="status"
      >
        <template v-if="transactionTheme === 'loading'" #icon>
          <t-loading size="small" />
        </template>
        <template #message>
          <div class="transaction-status">
            <span>{{ t(transaction.key) }}</span>
            <ExplorerLink :value="transaction.hash"></ExplorerLink>
          </div>
        </template>
      </t-alert>

      <t-alert
        v-for="item in pendingHere"
        :key="item.id"
        theme="warning"
        :message="t('terms.retry')"
      >
        <template #operation>
          <t-button
            variant="text"
            size="small"
            :loading="retrying === item.id"
            :disabled="busy || retrying !== null"
            @click="syncContent(item).then(refresh)"
          >
            <template #icon><RefreshIcon /></template>
            {{ t('ui.refresh') }}
          </t-button>
        </template>
      </t-alert>
      <t-card v-if="loadingDeployment || !walletReady || (loading && !project)">
        <t-skeleton
          theme="article"
          animation="gradient"
          role="status"
          :aria-label="t('ui.loading')"
        />
      </t-card>
      <template v-else-if="canRead">
        <t-card
          v-if="walletMatchesSession && route.name === 'project-new'"
          class="create-project-card"
        >
          <div class="project-client">
            <UserIdentity :role-label="t('work.roles.client')" :address="account" />
            <div class="signature-note">
              <InfoCircleIcon aria-hidden="true" size="16px" />
              <span>{{ t('ui.notice') }}</span>
            </div>
          </div>
          <t-divider class="participant-divider" />
          <t-dialog
            :visible="!!review"
            :header="t('ui.confirm')"
            v-bind="dialogLock(busy)"
            :confirm-btn="{ content: t('work.createProject'), loading: activeAction === 'create' }"
            width="min(540px, 94vw)"
            @close="!busy && (review = null)"
            @confirm="confirmCreate"
          >
            <template v-if="review">
              <t-alert theme="info" :message="t(busy ? transaction.key : 'ui.notice')" />
              <div
                v-for="(field, index) in ['client', 'freelancer', 'arbitrator']"
                :key="field"
                class="review-participant"
              >
                <UserAvatar
                  class="review-avatar"
                  :address="[account, ...review][index]"
                  size="32px"
                />
                <div>
                  <strong>{{ t('work.roles.' + field) }}</strong>
                  <code class="wallet-address">{{ [account, ...review][index] }}</code>
                </div>
              </div>
            </template>
          </t-dialog>
          <t-form
            :label-align="sidebar.isMobile ? 'top' : 'right'"
            :label-width="locale === 'en' ? 112 : 80"
            :data="newProject"
            :disabled="busy || !!review"
            reset-type="empty"
            @submit="createProject"
          >
            <t-row :gutter="24">
              <t-col v-for="field in ['freelancer', 'arbitrator']" :key="field" :span="12" :md="6">
                <t-form-item
                  :label="t('work.roles.' + field)"
                  :name="field"
                  :rules="participantRules"
                >
                  <UserSelectInput
                    v-model="newProject[field]"
                    :label="t('work.roles.' + field)"
                    :disabled="busy"
                    :excluded="[
                      account,
                      newProject[field === 'freelancer' ? 'arbitrator' : 'freelancer'],
                    ]"
                  />
                </t-form-item>
              </t-col>
            </t-row>
            <t-form-item>
              <t-space break-line>
                <t-button type="submit" :disabled="busy || !!review">{{
                  t('ui.confirm')
                }}</t-button>
                <t-button type="reset" variant="outline" :disabled="busy">
                  {{ t('form.reset') }}
                </t-button>
              </t-space>
            </t-form-item>
          </t-form>
        </t-card>
        <t-card v-if="project" class="numeric-title">
          <template #title
            ><ProjectTitle
              :id="String(project.id)"
              :name="canViewProfile && !profileLoading ? savedProfile.name : null"
          /></template>
          <template #actions>
            <t-dropdown
              :options="projectActions"
              :min-column-width="150"
              :max-column-width="260"
              trigger="click"
              placement="bottom-right"
              @click="projectAction"
            >
              <t-button
                size="medium"
                variant="text"
                shape="square"
                :loading="loading && !busy"
                :aria-label="t('ui.moreActions')"
                :title="t('ui.moreActions')"
              >
                <template #icon><MoreIcon /></template>
              </t-button>
            </t-dropdown>
          </template>
          <p class="workspace-actions">
            <t-tag theme="primary" variant="light">{{ t('work.roles.' + role) }}</t-tag>
            <ProjectStatusTag :status="projectStatus(project)" />
          </p>
          <div class="participants">
            <UserIdentity
              v-for="key in ['client', 'freelancer', 'arbitrator']"
              :key="key"
              :role-label="t('work.roles.' + key)"
              :address="project[key]"
              :nickname="participants[key]?.nickname ?? ''"
              :lookup="false"
            />
          </div>
          <t-tabs :value="tab" class="project-tabs" @change="changeTab">
            <t-tab-panel value="overview" :label="t('ui.overview')" />
            <t-tab-panel value="milestones" :label="t('work.milestones')" />
            <t-tab-panel v-if="canViewProfile" value="timeline" :label="t('timeline.title')" />
          </t-tabs>
          <div v-show="tab === 'overview'">
            <t-paragraph v-if="!canViewProfile"
              >{{ t('work.milestones') }} ·
              <span class="numeric">{{ String(project.milestoneCount) }}</span></t-paragraph
            >
            <t-skeleton
              v-if="profileLoading"
              theme="paragraph"
              animation="gradient"
              role="status"
              :aria-label="t('ui.loading')"
            />

            <t-alert
              v-else-if="profileStatus && !editing"
              theme="warning"
              :message="t(profileStatus)"
            />
            <div v-else-if="canViewProfile && sessionUser && !editing">
              <div v-if="canEditProfile" class="tab-actions">
                <t-button theme="primary" variant="text" @click="editing = true">
                  <template #icon><EditIcon /></template>{{ t('ui.edit') }}
                </t-button>
              </div>
              <dl v-for="key in ['name', 'brief', 'requirements']" :key="key">
                <dt>{{ t('work.profile.' + key) }}</dt>
                <dd class="profile-text">{{ profile[key] || '—' }}</dd>
              </dl>
            </div>
            <t-form
              v-else-if="canEditProfile && editing"
              class="workspace-form"
              label-align="top"
              :data="profile"
              :disabled="profileSaving"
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
              <t-button variant="text" :disabled="profileSaving" @click="cancelEdit">{{
                t('dashboard.cancel')
              }}</t-button>
            </t-form>
            <div
              v-if="walletMatchesSession && role === 'freelancer' && !project.accepted"
              class="workspace-actions"
            >
              <t-button
                :loading="activeAction === 'accept'"
                :disabled="busy || !project.milestoneCount"
                :aria-describedby="!project.milestoneCount ? 'accept-hint' : undefined"
                @click="
                  execute(
                    ({ registry }) => registry.acceptProject(project.id, project.milestoneCount),
                    { action: 'accept' },
                  )
                "
              >
                {{ t('work.acceptProject') }}
              </t-button>
              <t-text v-if="!project.milestoneCount" id="accept-hint" theme="secondary">
                {{ t('work.acceptMilestoneHint') }}
              </t-text>
            </div>
          </div>
          <template v-if="tab === 'milestones'">
            <div v-if="canAddMilestone" class="tab-actions">
              <t-button theme="primary" variant="text" :disabled="busy" @click="drawerOpen = true">
                <template #icon><AddIcon /></template>{{ t('work.addMilestone') }}
              </t-button>
            </div>
            <t-table
              v-if="project.milestones.length"
              :columns="milestoneColumns"
              :data="project.milestones"
              row-key="id"
              class="milestone-table"
              hover
              @row-click="({ row }) => openDetails(row.id)"
            >
              <template #id="{ row }">
                <t-button
                  theme="primary"
                  variant="text"
                  size="small"
                  :aria-label="t('work.milestoneNumber', { id: String(row.id) })"
                  @click.stop="openDetails(row.id)"
                >
                  <span class="numeric">#{{ String(row.id) }}</span>
                  <template #suffix><ChevronRightIcon /></template>
                </t-button>
              </template>
              <template #name="{ row }">
                <t-skeleton
                  v-if="canViewProfile && !milestoneTerms.has(row.id)"
                  theme="text"
                  role="status"
                  :aria-label="t('ui.loading')"
                  animation="gradient"
                />
                <span v-else class="milestone-name">{{
                  milestoneTerms.get(row.id)?.records?.name || '—'
                }}</span>
              </template>
              <template #state="{ row }"
                ><t-tag
                  :theme="
                    Number(row.state) === states.disputed
                      ? 'danger'
                      : Number(row.state) === states.settled
                        ? 'success'
                        : 'primary'
                  "
                  variant="light"
                  >{{ t('work.states.' + Number(row.state)) }}</t-tag
                ></template
              >
              <template #amount="{ row }"
                ><span class="numeric eth-amount">{{ formatEther(row.amount) }} ETH</span></template
              >
              <template #dueAt="{ row }"
                ><span class="numeric">{{ formatUnixSeconds(row.dueAt, locale) }}</span></template
              >
            </t-table>
            <t-empty v-else class="empty-milestones" size="small" :title="t('work.noMilestones')" />
            <t-drawer
              v-if="canAddMilestone"
              :visible="drawerOpen"
              :header="t('work.addMilestone')"
              placement="right"
              size="min(560px,100vw)"
              destroy-on-close
              :close-btn="!busy"
              :close-on-overlay-click="!busy"
              :close-on-esc-keydown="!busy"
              @close="!busy && closeMilestone()"
            >
              <t-alert v-if="busy" class="form-status" theme="info" :message="t(transaction.key)" />
              <t-form
                ref="milestoneForm"
                :data="terms"
                label-align="top"
                :disabled="busy"
                @submit="addMilestone"
              >
                <TermsFields v-model="terms" />
              </t-form>
              <template #footer>
                <t-space>
                  <t-button
                    theme="default"
                    variant="outline"
                    :disabled="busy"
                    @click="closeMilestone"
                    >{{ t('dashboard.cancel') }}</t-button
                  >
                  <t-button
                    theme="primary"
                    :loading="activeAction === 'milestone'"
                    :disabled="busy"
                    @click="milestoneForm.submit()"
                    >{{ t('work.addMilestone') }}</t-button
                  >
                </t-space>
              </template>
            </t-drawer>
          </template>
          <ProjectTimeline
            v-if="tab === 'timeline' && project && deployment && canViewProfile"
            :key="account"
            :participants="participants"
            :milestone-terms="milestoneTerms"
            :registry="deployment.contracts.ProjectRegistry"
            :project-id="String(project.id)"
            @open-milestone="openDetails"
          />
        </t-card>
        <p v-else-if="route.name !== 'project-new' && !loading && !readStatus">
          {{ t('work.selectProject') }}
        </p>

        <t-drawer
          v-if="project"
          :visible="Boolean(activeMilestone)"
          :footer="Boolean(detail?.actions.length)"
          :close-btn="!busy"
          :close-on-esc-keydown="!busy && !detail?.dialogOpen"
          placement="right"
          size="min(760px, 100vw)"
          :close-on-overlay-click="!busy && !detail?.dialogOpen"
          destroy-on-close
          @close="!busy && !detail?.dialogOpen && closeDetails()"
        >
          <template #header>
            <span v-if="activeMilestone" class="numeric">{{
              t('work.milestoneNumber', { id: String(activeMilestone.id) })
            }}</span>
          </template>
          <div class="workspace-layout feedback-stack">
            <t-alert
              v-if="busy && !detail?.dialogOpen"
              theme="info"
              :message="t(transaction.key)"
            />
            <MilestoneActions
              v-if="activeMilestone"
              ref="detail"
              :key="String(project.id) + ':' + String(activeMilestone.id)"
              v-model:tab="milestoneTab"
              :status="busy ? t(transaction.key) : ''"
              :milestone="activeMilestone"
              :terms-data="milestoneTerms.get(activeMilestone.id)"
              :role="role"
              :accepted="project.accepted"
              :enabled="walletMatchesSession"
              :busy="busy"
              :active-action="activeAction"
              :project="project"
              @save-activity="saveActivity"
              @save-terms="saveTerms"
              @execute="execute"
            />
          </div>
          <template #footer>
            <div class="detail-actions">
              <t-button
                v-for="action in detail?.actions"
                :key="action.id"
                :variant="action.secondary ? 'outline' : 'base'"
                :disabled="busy"
                @click="detail.open(action.id)"
                ><span class="numeric eth-amount">{{ action.label }}</span></t-button
              >
            </div>
          </template>
        </t-drawer>
      </template>
    </div>
  </div>
</template>

<style scoped>
.form-status {
  margin-bottom: 16px;
}
.detail-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: flex-end;
}
.detail-actions :deep(.t-button) {
  margin: 0;
  max-width: 100%;
  white-space: normal;
  height: auto;
  min-height: 32px;
  overflow-wrap: anywhere;
}
.detail-actions :deep(.t-button__text) {
  white-space: normal;
}

.create-project-card {
  width: 100%;
  max-width: 72rem;
  box-sizing: border-box;
}
.project-client {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 16px 24px;
}
.signature-note {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  color: var(--td-text-color-secondary);
  font: var(--td-font-body-medium);
}
.signature-note :first-child {
  flex-shrink: 0;
  margin-top: 3px;
  color: var(--td-brand-color);
}
.participant-divider {
  margin-block: 20px 24px;
}
.review-participant {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 16px;
}
.review-avatar {
  flex-shrink: 0;
}
.review-participant .wallet-address {
  display: block;
  margin-top: 4px;
  color: var(--td-text-color-primary);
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
.workspace-layout :deep(.workspace-form) {
  margin-top: 20px;
}
.participants {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr));
  gap: 16px;
  padding-block: 12px;
}
.workspace-detail :deep(.tab-actions) {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 12px;
}
.empty-milestones {
  padding-block: clamp(32px, 6vh, 64px);
}
.milestone-table :deep(tbody tr) {
  cursor: pointer;
}
.milestone-name {
  font-weight: 500;
  overflow-wrap: anywhere;
  color: var(--td-text-color-primary);
}
.project-tabs {
  margin-block: 16px;
}
.profile-text {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  margin: 4px 0;
  color: var(--td-text-color-secondary);
}
.workspace-layout :deep(.workspace-form h3),
.workspace-layout :deep(.input-hint) {
  margin: 0 0 12px;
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
.transaction-status {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px 16px;
  justify-content: space-between;
}
.wallet-address {
  overflow-wrap: anywhere;
  font-family: monospace;
}
</style>
