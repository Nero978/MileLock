<script setup>
import { JumpIcon } from 'tdesign-icons-vue-next'
import { useI18n } from 'vue-i18n'
import { explorerUrl } from '@/contracts/milelock.js'
defineProps({ value: { type: String, required: true }, address: Boolean, readContract: Boolean })
const { t } = useI18n()
</script>
<template>
  <t-link
    class="explorer"
    theme="primary"
    hover="underline"
    :href="explorerUrl(value, address, readContract)"
    :title="value"
    target="_blank"
    rel="noopener noreferrer"
  >
    <slot>{{ t('ui.explore') }}</slot><template #suffixIcon><JumpIcon /></template>
  </t-link>
</template>
<style scoped>
.explorer {
  font-size: var(--td-font-size-body-small);
  max-width: 100%;
  overflow-wrap: anywhere;
}
</style>
