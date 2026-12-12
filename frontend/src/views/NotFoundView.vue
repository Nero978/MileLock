<script setup>
import { useI18n } from 'vue-i18n'
const { t } = useI18n({ useScope: 'global' })
</script>
<template>
  <section class="not-found shell">
    <p class="eyebrow">404</p>
    <h1>{{ t('ui.notFound') }}</h1>
    <p>{{ t('ui.notFoundDescription') }}</p>
    <RouterLink class="primary-link" to="/">{{ t('ui.backHome') }} →</RouterLink>
  </section>
</template>
