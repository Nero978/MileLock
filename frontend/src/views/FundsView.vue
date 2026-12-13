<script setup>
import { projectLocation } from '@/utils/projectTabs.js'
import ExplorerLink from '@/components/common/ExplorerLink.vue'
import { computed, reactive, ref, watch } from 'vue'
import { BrowserProvider, formatEther } from 'ethers'
import { useI18n } from 'vue-i18n'
import { RefreshIcon, ArrowUpIcon, ArrowDownIcon } from 'tdesign-icons-vue-next'
import { api } from '@/api/client.js'
import PageHeader from '@/components/common/PageHeader.vue'
import WalletAddress from '@/components/common/WalletAddress.vue'
import BalanceAmount from '@/components/common/BalanceAmount.vue'
import WithdrawButton from '@/components/common/WithdrawButton.vue'
import WalletRecoveryDialog from '@/components/common/WalletRecoveryDialog.vue'
import { useDapp } from '@/composables/useDapp.js'
import { useFunds } from '@/composables/useFunds.js'
import { chainId, getContracts, projectIdOf } from '@/contracts/milelock.js'
import { formatUnixSeconds } from '@/utils/dateTime.js'
import { fundFilters } from '@/utils/funds.js'

const { t, locale } = useI18n()
const {
  account,
  wallet,
  deployment,
  walletIssue,
  walletMatchesSession,
  loadingDeployment,
  walletReady,
} = useDapp()
const recovery = ref(false)
const ready = computed(() => !!deployment.value && !walletIssue.value && walletMatchesSession.value)
const balances = ref(null)
const readFailed = ref(false)
const revision = ref(0)
watch(
  [ready, account, deployment, revision],
  async ([ok, address, manifest], _, onCleanup) => {
    let stale = false
    onCleanup(() => {
      stale = true
    })
    balances.value = null
    readFailed.value = false
    if (!ok) return
    try {
      const provider = new BrowserProvider(wallet, Number(chainId), { cacheTimeout: -1 })
      const blockTag = await provider.getBlockNumber()
      const [credits, balance] = await Promise.all([
        getContracts(manifest.contracts, provider).escrow.withdrawable(address, { blockTag }),
        provider.getBalance(address, blockTag),
      ])
      if (!stale) balances.value = { credits, balance }
    } catch {
      if (!stale) readFailed.value = true
    }
  },
  { immediate: true },
)

const view = ref('transactions')
const form = reactive({ kind: '', project: '', dates: [] })
const filters = ref({})
const history = computed(() => view.value === 'withdrawals')
const types = computed(() =>
  ['approval', 'award', 'refund', 'withdrawal'].map((value) => ({
    value,
    label: t('funds.' + value),
  })),
)
function apply() {
  const project = form.project.trim()
  if (!history.value && project && projectIdOf(project) === null) {
    MessagePlugin.warning(t('work.errors.projectId'))
    return
  }
  const [start, end] = form.dates ?? []
  filters.value = fundFilters(
    history.value ? '' : form.kind,
    history.value ? '' : project,
    start,
    end,
  )
  return true
}
function reset() {
  form.kind = ''
  form.project = ''
  form.dates = []
  apply()
}
watch(view, reset, { flush: 'sync' })
const scope = computed(() =>
  ready.value
    ? {
        registry: deployment.value.contracts.ProjectRegistry,
        account: account.value,
        view: view.value,
        filters: filters.value,
      }
    : null,
)
const { summary, rows, next, state, through, loading, failed, load } = useFunds(
  scope,
  async (path, params) => {
    const { data } = await api.get('/funds/' + path, { params, milelockAuth: true })
    return data
  },
)
const pendingAction = ref(null)
watch(
  loading,
  (value) => {
    if (!value) pendingAction.value = null
  },
  { flush: 'sync' },
)
function submit(action) {
  if (loading.value || pendingAction.value || !ready.value) return
  pendingAction.value = action
  if (action === 'refresh') refresh()
  else if (action === 'more') void load(next.value)
  else if (action === 'reset') reset()
  else if (!apply()) pendingAction.value = null
}
function refresh() {
  revision.value++
  void load()
}
const eth = (amount) => (amount == null ? '—' : formatEther(amount) + ' ETH')
</script>

<template>
  <PageHeader :title="t('funds.title')">
    <t-button
      variant="outline"
      :disabled="!ready || loading"
      :loading="pendingAction === 'refresh'"
      @click="submit('refresh')"
      ><template #icon><RefreshIcon /></template>{{ t('ui.refresh') }}</t-button
    >
  </PageHeader>
  <WalletRecoveryDialog v-model="recovery" />
  <t-skeleton
    v-if="loadingDeployment || !walletReady"
    theme="paragraph"
    animation="gradient"
    role="status"
    :aria-label="t('ui.loading')"
  />
  <t-space v-else-if="walletIssue" align="center" break-line
    >{{ t('wallet.recovery.' + walletIssue) }}
    <t-button @click="recovery = true">{{ t('wallet.recovery.open') }}</t-button></t-space
  >
  <p v-else-if="!deployment">{{ t('work.noDeployment') }}</p>
  <div v-if="ready" class="feedback-stack">
    <div class="identity">
      <t-tag theme="primary" variant="light">Sepolia</t-tag><WalletAddress :address="account" />
    </div>
    <t-alert v-if="readFailed" theme="warning" :message="t('work.errors.read')" />
    <section class="overview">
      <div class="available">
        <span>{{ t('dashboard.balance') }}</span>
        <BalanceAmount class="total" :amount="balances?.credits" :loading="!readFailed" />
        <WithdrawButton :credits="balances?.credits" @confirmed="refresh" />
      </div>
      <div class="stats">
        <div v-for="key in ['incoming', 'withdrawn']" :key="key">
          <span>{{ t('funds.' + key) }}</span>
          <BalanceAmount
            class="total"
            :amount="through == null ? null : summary?.[key]"
            :loading="!failed && (loading || state === 'running')"
          />
        </div>
        <div class="wallet">
          {{ t('ui.walletBalance') }}
          <BalanceAmount class="wallet-amount" :amount="balances?.balance" :loading="!readFailed" />
        </div>
      </div>
    </section>
    <t-card body-class-name="feedback-stack">
      <t-tabs v-model="view">
        <t-tab-panel
          v-for="key in ['transactions', 'withdrawals']"
          :key="key"
          :value="key"
          :label="t('funds.' + key)"
        />
      </t-tabs>
      <t-form class="filters" :data="form" :disabled="loading" @submit="submit('filter')">
        <template v-if="!history">
          <t-select
            v-model="form.kind"
            clearable
            :options="types"
            :placeholder="t('funds.types')"
            :aria-label="t('funds.types')"
          />
          <t-input
            v-model="form.project"
            clearable
            maxlength="78"
            :input-props="{ inputmode: 'numeric' }"
            :placeholder="t('funds.project')"
            :aria-label="t('funds.project')"
          />
        </template>
        <t-date-range-picker
          v-model="form.dates"
          clearable
          value-type="YYYY-MM-DD"
          :placeholder="[t('funds.start'), t('funds.end')]"
          :popup-props="{ overlayClassName: 'funds-calendar' }"
        />
        <t-space>
          <t-button variant="outline" type="submit" :loading="pendingAction === 'filter'">{{
            t('funds.filter')
          }}</t-button>
          <t-button variant="text" :loading="pendingAction === 'reset'" @click="submit('reset')">{{
            t('funds.reset')
          }}</t-button>
        </t-space>
      </t-form>
      <div class="note" role="status">
        <span v-if="through != null"
          >{{ t('timeline.indexedThrough', { block: through }) }} ·
        </span>
        {{ state === 'idle' ? t('funds.finality') : t('timeline.' + state) }}
      </div>
      <div class="feedback-stack ledger-results">
        <t-alert v-if="failed" theme="warning" :message="t('funds.error')" />
        <t-skeleton
          v-if="loading && !rows.length"
          theme="paragraph"
          animation="gradient"
          role="status"
          :aria-label="t('ui.loading')"
        />
        <t-empty
          v-else-if="!rows.length && !failed && state === 'idle'"
          size="small"
          :title="t('funds.empty')"
        />
        <ul v-else-if="rows.length">
          <li
            v-for="row in rows"
            :key="row.tx_hash + ':' + row.log_index"
            :class="{ out: row.kind === 'withdrawal', refund: row.kind === 'refund' }"
          >
            <div class="symbol">
              <ArrowUpIcon v-if="row.kind === 'withdrawal'" /><ArrowDownIcon v-else />
            </div>
            <div>
              <b>{{ t('funds.' + row.kind) }}</b>
              <small>{{ formatUnixSeconds(row.block_time, locale) }}</small>
            </div>
            <router-link
              v-if="row.project_id"
              :to="
                projectLocation(
                  row.project_id,
                  'milestones',
                  row.milestone_id,
                  row.kind === 'approval' ? 'delivery' : 'disputes',
                )
              "
              >{{
                t('funds.source', { project: row.project_id, id: row.milestone_id })
              }}</router-link
            >
            <WalletAddress v-else :address="row.account" />
            <div class="amount">
              <b class="numeric"
                >{{ row.kind === 'withdrawal' ? '−' : '+' }}{{ eth(row.amount) }}</b
              >
              <ExplorerLink :value="row.tx_hash">{{ t('funds.confirmed') }}</ExplorerLink>
            </div>
          </li>
        </ul>
      </div>
      <t-button
        v-if="next"
        block
        variant="text"
        :disabled="loading"
        :loading="pendingAction === 'more'"
        @click="submit('more')"
        >{{ t('timeline.more') }}</t-button
      >
    </t-card>
  </div>
</template>
<style scoped>
.identity,
.filters,
.wallet {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.overview,
.stats,
li {
  display: grid;
  align-items: center;
  gap: 20px;
}
.overview {
  grid-template-columns: 2fr 3fr;
  background: var(--td-bg-color-container);
  border: 1px solid var(--td-component-border);
  border-radius: var(--td-radius-large);
  overflow: hidden;
}
.available,
.stats {
  padding: 26px;
  min-width: 0;
}
.available {
  background: var(--td-brand-color-light);
  height: 100%;
  box-sizing: border-box;
}
.stats {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.wallet {
  grid-column: 1/-1;
  border-top: 1px solid var(--td-component-border);
  padding-top: 16px;
}
.wallet-amount {
  flex: 1 1 7rem;
  font-weight: bold;
}
.total {
  font-weight: bold;
  margin: 8px 0;
  font-size: clamp(18px, 2vw, 25px);
  line-height: 1.4;
}
.numeric {
  overflow-wrap: anywhere;
}
.available .total {
  font-size: clamp(24px, 3vw, 34px);
  margin: 8px 0 18px;
}
.filters > :deep(.t-select__wrap),
.filters > :deep(.t-input__wrap) {
  flex: 0 1 155px;
  min-width: 0;
}
.filters > :deep(.t-date-range-picker) {
  flex: 0 1 290px;
  min-width: 0;
}
small,
.note,
.wallet,
.stats span {
  color: var(--td-text-color-secondary);
}
small {
  display: block;
  margin-top: 4px;
  font-size: 12px;
}
.ledger-results {
  min-block-size: 5rem;
}
.note {
  font-size: 13px;
}
ul {
  list-style: none;
  margin: 0;
  padding: 0;
}
li {
  grid-template-columns: auto minmax(0, 1fr) minmax(0, 1fr) minmax(0, 1fr);
  padding: 17px 0;
  border-top: 1px solid var(--td-component-border);
  --ink: var(--td-success-color);
}
.out {
  --ink: var(--td-text-color-primary);
}
.refund {
  --ink: var(--td-brand-color);
}
.amount {
  display: flex;
  flex-direction: column;
  gap: 4px;
  align-items: flex-end;
  text-align: right;
  color: var(--ink);
  font-size: 16px;
}
.symbol {
  display: grid;
  place-items: center;
  background: var(--td-bg-color-secondarycontainer);
  color: var(--ink);
  width: 36px;
  height: 36px;
  border-radius: 50%;
  font-size: 20px;
}
a {
  color: var(--td-brand-color);
  overflow-wrap: anywhere;
}
@media (max-width: 900px) {
  .overview {
    grid-template-columns: 1fr;
    gap: 0;
  }
  .available,
  .stats {
    padding: 18px;
  }
  li {
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: 6px;
  }
  .symbol {
    display: none;
  }
  .amount {
    grid-column: 2;
    grid-row: 1/3;
  }
  .filters > :deep(.t-select__wrap),
  .filters > :deep(.t-input__wrap) {
    flex: 1 1 125px;
  }
}
@media (max-width: 640px) {
  .filters > :deep(.t-date-range-picker) {
    flex-basis: 100%;
  }
  :global(.funds-calendar .t-date-range-picker__panel-content-wrapper) {
    flex-direction: column;
    max-height: 70vh;
    overflow-y: auto;
  }
}
</style>
