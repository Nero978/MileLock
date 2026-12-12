<script setup>
import UserAvatar from './UserAvatar.vue'
import { computed, ref, watch } from 'vue'
import { isAddress } from 'ethers'
import { useI18n } from 'vue-i18n'
import { searchUsers } from '@/api/users.js'
import { shortAddress } from '@/utils/address.js'

const props = defineProps({
  disabled: Boolean,
  excluded: { type: Array, default: () => [] },
  label: { type: String, required: true },
})
const value = defineModel({ type: String, required: true })
const { t } = useI18n()
const open = ref(false)
const loading = ref(false)
const results = ref([])
const selected = ref(null)
const active = ref(-1)
const query = computed(() => value.value.trim())
const searching = computed(() => open.value && !props.disabled && query.value.length >= 2)
const candidates = computed(() =>
  results.value.filter(
    (user) =>
      (!isAddress(query.value) ||
        user.wallet_address.toLowerCase() === query.value.toLowerCase()) &&
      !props.excluded.some(
        (address) => address.trim().toLowerCase() === user.wallet_address.toLowerCase(),
      ),
  ),
)
const visible = computed(
  () => searching.value && (!isAddress(query.value) || candidates.value.length > 0),
)
const display = computed(() =>
  selected.value?.wallet_address === value.value &&
  selected.value.nickname !== shortAddress(value.value)
    ? selected.value.nickname + ' · ' + shortAddress(value.value)
    : value.value,
)

watch([query, searching], ([term, show], _, onCleanup) => {
  results.value = []
  active.value = -1
  loading.value = show
  if (!show) return
  const controller = new AbortController()
  const timer = setTimeout(async () => {
    try {
      const users = await searchUsers(term, controller.signal)
      if (!controller.signal.aborted) results.value = users
    } catch {
      if (!controller.signal.aborted) {
        open.value = false
        MessagePlugin.warning(t('form.userSearchFailed'))
      }
    } finally {
      if (!controller.signal.aborted) loading.value = false
    }
  }, 300)
  onCleanup(() => {
    clearTimeout(timer)
    controller.abort()
  })
})
watch(value, (current) => {
  if (!current) {
    selected.value = null
    open.value = false
  }
})
function input(text) {
  selected.value = null
  value.value = text
  open.value = Boolean(text)
}
function choose(user) {
  selected.value = user
  value.value = user.wallet_address
  open.value = false
}
async function paste() {
  try {
    input((await navigator.clipboard.readText()).trim().slice(0, 254))
  } catch {
    MessagePlugin.warning(t('ui.clipboard'))
  }
}
function keyboard(event) {
  if (event.isComposing || !visible.value) return
  const size = candidates.value.length
  if (event.key === 'Escape') {
    open.value = false
    return
  }
  if (event.key === 'Enter') {
    if (active.value >= 0 || !isAddress(query.value)) event.preventDefault()
    if (candidates.value[active.value]) choose(candidates.value[active.value])
    else if (size === 1 && !isAddress(query.value)) choose(candidates.value[0])
    return
  }
  if (!size || !['ArrowUp', 'ArrowDown'].includes(event.key)) return
  event.preventDefault()
  const direction = event.key === 'ArrowDown' ? 1 : -1
  active.value =
    active.value < 0 ? (direction === 1 ? 0 : size - 1) : (active.value + direction + size) % size
  panel.value?.children[active.value]?.scrollIntoView({ block: 'nearest' })
}
const panel = ref(null)
</script>
<template>
  <div class="user-picker" @keydown="keyboard">
    <t-select-input
      allow-input
      clearable
      :disabled="disabled"
      :value="display"
      :input-value="value"
      :input-props="{
        maxlength: 254,
        inputProps: { 'aria-label': label, spellcheck: false },
      }"
      :placeholder="t('form.userSearch')"
      :popup-visible="visible"
      :popup-props="{ overlayInnerStyle: { padding: '4px' } }"
      @input-change="input"
      @popup-visible-change="open = $event"
      @blur="open = false"
      @clear="input('')"
    >
      <template #suffix
        ><t-button
          type="button"
          variant="text"
          size="small"
          :disabled="disabled"
          @click.stop="paste"
          >{{ t('ui.paste') }}</t-button
        ></template
      >
      <template #panel>
        <div v-if="loading" class="hint"><t-loading size="small" :text="t('ui.loading')" /></div>
        <div v-else-if="!candidates.length" class="hint" role="status">
          {{ t('form.noUser') }}
        </div>
        <div v-else ref="panel" class="candidates" role="listbox" :aria-label="label">
          <button
            v-for="(user, index) in candidates"
            :key="user.wallet_address"
            type="button"
            role="option"
            :aria-selected="active === index"
            @mousedown.prevent
            @click="choose(user)"
            @mouseenter="active = index"
          >
            <UserAvatar :address="user.wallet_address" size="24px" class="candidate-avatar" />
            <strong v-if="user.nickname !== shortAddress(user.wallet_address)">{{
              user.nickname
            }}</strong>
            <code>{{ user.wallet_address }}</code>
          </button>
        </div>
      </template>
    </t-select-input>
  </div>
</template>
<style scoped>
.user-picker {
  width: 100%;
  min-width: 0;
}
.hint {
  padding: 10px;
  color: var(--td-text-color-secondary);
  white-space: normal;
}
.candidates {
  max-height: 256px;
  overflow: auto;
}
.candidates button {
  display: block;
  width: 100%;
  padding: 8px 12px;
  border: 0;
  background: transparent;
  color: var(--td-text-color-primary);
  font: inherit;
  text-align: left;
  cursor: pointer;
  white-space: normal;
  overflow-wrap: anywhere;
  border-radius: var(--td-radius-default);
}
.candidates button[aria-selected='true'],
.candidates button:hover {
  background: var(--td-bg-color-container-hover);
}
.candidate-avatar {
  float: left;
  margin-right: 8px;
}
.candidates code {
  display: block;
  font-size: 12px;
  color: var(--td-text-color-secondary);
}
</style>
