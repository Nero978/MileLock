<script setup>
import { dialogLock } from '@/composables/useSubmission.js'
import { hexlify, toUtf8Bytes } from 'ethers'
import { computed, ref, watch, onUnmounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { requestEmailCode, verifyEmail } from '@/api/users.js'
import { useDapp } from '@/composables/useDapp.js'

defineProps({ verified: Boolean })
const visible = defineModel({ type: Boolean, required: true })
const emit = defineEmits(['saved'])
const { t } = useI18n()
const { wallet, account, walletMatchesSession } = useDapp()
const draft = ref('')
const email = computed(() => draft.value.trim().toLowerCase())
const code = ref('')
const challenge = ref(null)
const sending = ref(false)
const saving = ref(false)
const remaining = ref(0)
const ready = computed(() => challenge.value?.email === email.value && /^\d{6}$/.test(code.value))
let timer
function countdown(seconds) {
  clearInterval(timer)
  const until = Date.now() + seconds * 1000
  remaining.value = seconds
  timer = setInterval(() => {
    remaining.value = Math.max(0, Math.ceil((until - Date.now()) / 1000))
    if (!remaining.value) clearInterval(timer)
  }, 1000)
}
onUnmounted(() => clearInterval(timer))
watch(visible, (open) => {
  if (!open) {
    draft.value = ''
    code.value = ''
  }
})
watch(email, () => {
  code.value = ''
})
async function send() {
  if (!visible.value || sending.value || saving.value || remaining.value) return
  const target = email.value
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(target)) {
    MessagePlugin.warning(t('profile.badEmail'))
    return
  }
  sending.value = true
  try {
    const { message, retry_after } = await requestEmailCode(target)
    challenge.value = { email: target, message }
    code.value = ''
    countdown(retry_after)
    MessagePlugin.success(t('profile.sent'))
  } catch (error) {
    const status = error.response?.status
    if (status === 429) countdown(Number(error.response.headers['retry-after']) || 60)
    MessagePlugin.error(
      t(
        status === 429
          ? 'profile.wait'
          : status === 422
            ? 'profile.badEmail'
            : 'profile.unavailable',
      ),
    )
  } finally {
    sending.value = false
  }
}
async function save() {
  if (!visible.value || !ready.value || saving.value || sending.value) return
  const { email: target, message } = challenge.value
  saving.value = true
  try {
    let signature
    if (message) {
      if (!walletMatchesSession.value) {
        MessagePlugin.warning(t('wallet.recovery.account'))
        return
      }
      const address = account.value
      signature = await wallet.request({
        method: 'personal_sign',
        params: [hexlify(toUtf8Bytes(message)), address],
      })
      if (address !== account.value || !walletMatchesSession.value) return
    }
    const user = await verifyEmail(target, code.value, signature)
    challenge.value = null
    visible.value = false
    emit('saved', user)
  } catch (error) {
    const status = error.response?.status
    const key =
      error.code === 4001
        ? 'work.auth.declined'
        : status === 409
          ? 'profile.taken'
          : status === 403
            ? 'wallet.recovery.account'
            : status === 400
              ? 'profile.badCode'
              : 'profile.failed'
    MessagePlugin.error(t(key))
  } finally {
    saving.value = false
  }
}
</script>
<template>
  <t-dialog
    v-bind="dialogLock(saving || sending)"
    :visible="visible"
    width="min(460px, 92vw)"
    :header="t(verified ? 'profile.change' : 'profile.bind')"
    :confirm-btn="{ content: t('profile.save'), disabled: !ready || sending, loading: saving }"
    @close="!sending && !saving && (visible = false)"
    @confirm="save"
  >
    <t-form label-align="top" @submit="save">
      <t-form-item :label="t('profile.email')">
        <t-input
          v-model="draft"
          type="text"
          :input-props="{ inputmode: 'email', autocomplete: 'email' }"
          placeholder="name@example.com"
          maxlength="254"
          :disabled="sending || saving"
        />
      </t-form-item>
      <t-form-item :label="t('profile.code')">
        <div class="code">
          <t-input
            v-model="code"
            class="numeric"
            :input-props="{ inputmode: 'numeric', autocomplete: 'one-time-code' }"
            maxlength="6"
            :disabled="saving || sending || challenge?.email !== email"
          />
          <t-button
            type="button"
            variant="outline"
            :loading="sending"
            :disabled="saving || !!remaining || !email"
            @click="send"
            >{{ remaining ? remaining + 's' : t('profile.send') }}</t-button
          >
        </div>
      </t-form-item>
    </t-form>
    <t-paragraph>{{ t('profile.expires') }}</t-paragraph>
    <t-alert v-if="verified" theme="info" :message="t('profile.sign')" />
  </t-dialog>
</template>
<style scoped>
.code {
  display: flex;
  gap: 8px;
  width: 100%;
  min-width: 0;
}
</style>
