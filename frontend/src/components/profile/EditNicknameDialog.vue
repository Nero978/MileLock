<script setup>
import { dialogLock } from '@/composables/useSubmission.js'
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { updateNickname } from '@/api/users.js'

const props = defineProps({ nickname: { type: String, required: true } })
const visible = defineModel({ type: Boolean, required: true })
const emit = defineEmits(['saved'])
const { t } = useI18n()
const draft = ref('')
const busy = ref(false)
watch(visible, (open) => {
  if (open) draft.value = props.nickname
})
async function save() {
  if (!visible.value || busy.value || draft.value.trim() === props.nickname) return
  const name = draft.value.trim()
  if ([...name].length < 2 || [...name].length > 32) {
    MessagePlugin.warning(t('profile.hint'))
    return
  }
  busy.value = true
  try {
    const user = await updateNickname(name)
    visible.value = false
    emit('saved', user)
  } catch {
    MessagePlugin.error(t('profile.failed'))
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <t-dialog
    v-bind="dialogLock(busy)"
    :visible="visible"
    width="min(440px, 92vw)"
    :header="t('profile.rename')"
    :confirm-btn="{
      content: t('profile.save'),
      loading: busy,
      disabled: draft.trim() === nickname,
    }"
    @close="!busy && (visible = false)"
    @confirm="save"
  >
    <t-input
      v-model="draft"
      :disabled="busy"
      :aria-label="t('profile.nickname')"
      maxlength="32"
      clearable
      @enter="save"
    />
    <t-paragraph>{{ t('profile.hint') }}</t-paragraph>
  </t-dialog>
</template>
