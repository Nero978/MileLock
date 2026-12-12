<script setup>
import { Link } from 'tdesign-vue-next'
import { useI18n } from 'vue-i18n'

const { t } = useI18n({ useScope: 'global' })
</script>

<template>
  <Link class="skip-link" href="#main-content" theme="primary">{{ t('ui.skipContent') }}</Link>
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
