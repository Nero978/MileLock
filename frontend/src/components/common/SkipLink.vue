<script setup>
import { useI18n } from 'vue-i18n'

const { t } = useI18n({ useScope: 'global' })
</script>

<template>
  <t-link class="skip-link" href="#main-content" theme="primary">{{ t('ui.skipContent') }}</t-link>
</template>

<style scoped>
.skip-link {
  position: fixed;
  top: -5rem;
  left: 1rem;
  z-index: 200;
  padding: 1rem;
  background: var(--td-bg-color-container);
}
.skip-link:focus {
  top: 1rem;
}
</style>
