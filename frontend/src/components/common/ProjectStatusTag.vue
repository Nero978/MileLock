<script setup>
import { useI18n } from 'vue-i18n'
import { statusThemes } from '@/utils/projectStatus.js'

defineProps({ status: { type: String, required: true } })
const { t } = useI18n()
</script>

<template>
  <t-tag :theme="statusThemes[status]" variant="light">{{ t('projectStatus.' + status) }}</t-tag>
</template>
