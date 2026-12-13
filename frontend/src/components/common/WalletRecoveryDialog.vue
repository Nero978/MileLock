<script setup>
import { dialogLock } from '@/composables/useSubmission.js'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDapp } from '@/composables/useDapp.js'

const visible = defineModel({ type: Boolean, required: true })
const { t } = useI18n({ useScope: 'global' })
const { walletIssue, connectWallet, switchToSepolia, signIn } = useDapp()
const busy = ref(false)
const actions = {
  connect: { label: 'wallet.connect', run: connectWallet },
  network: { label: 'wallet.switchToSepolia', run: switchToSepolia },
  account: { label: 'work.auth.signIn', run: signIn },
}
const action = computed(() => actions[walletIssue.value])

watch(walletIssue, (issue) => {
  if (!issue) visible.value = false
})

async function recover() {
  if (!action.value || busy.value) return
  busy.value = true
  try {
    await action.value.run()
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <t-dialog
    v-bind="dialogLock(busy)"
    :visible="visible"
    :header="t('wallet.recovery.title')"
    width="min(28rem, calc(100vw - 2rem))"
    :confirm-btn="action ? { content: t(action.label), loading: busy } : null"
    @close="!busy && (visible = false)"
    @confirm="recover"
  >
    <p v-if="walletIssue">{{ t('wallet.recovery.' + walletIssue) }}</p>
  </t-dialog>
</template>
