<script setup>
import { useI18n } from 'vue-i18n'
defineProps({ value: { type: String, required: true } })
const { t } = useI18n()
async function copy(value) {
  try {
    await navigator.clipboard.writeText(value)
    MessagePlugin.success(t('detail.copied'))
  } catch {
    MessagePlugin.warning(t('detail.manual'))
  }
}
</script>
<template>
  <div class="hash">
    <code>{{ value }}</code><t-button
      size="small"
      variant="text"
      shape="square"
      :aria-label="t('detail.copy')"
      :title="t('detail.copy')"
      @click="copy(value)"
      ><template #icon><CopyIcon /></template
    ></t-button>
  </div>
</template>
<style scoped>
.hash {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  color: var(--td-text-color-secondary);
}
code {
  overflow-wrap: anywhere;
  font-size: 12px;
  user-select: all;
}
</style>
