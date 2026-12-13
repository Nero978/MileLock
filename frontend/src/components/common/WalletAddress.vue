<script setup>
import ExplorerLink from '@/components/common/ExplorerLink.vue'
import { useI18n } from 'vue-i18n'
import { shortAddress, copyAddress } from '@/utils/address.js'
defineProps({ address: { type: String, required: true } })
const { t } = useI18n()
</script>
<template>
  <span class="address">
    <t-tooltip :content="address"
      ><ExplorerLink address :value="address" :aria-label="t('ui.explore') + ' ' + address">{{
        shortAddress(address)
      }}</ExplorerLink></t-tooltip
    >
    <t-button
      size="small"
      variant="text"
      shape="square"
      :aria-label="t('ui.copy')"
      :title="t('ui.copy')"
      @click="copyAddress(address, t)"
      ><template #icon><CopyIcon /></template
    ></t-button>
  </span>
</template>
<style scoped>
.address {
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
}
</style>
