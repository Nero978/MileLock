<script setup>
import { useI18n } from 'vue-i18n'
const { t } = useI18n({ useScope: 'global' })
</script>
<template>
  <section class="not-found shell">
    <p class="eyebrow"><t-text strong theme="secondary">404</t-text></p>
    <t-title level="h1">{{ t('ui.notFound') }}</t-title>
    <t-paragraph>{{ t('ui.notFoundDescription') }}</t-paragraph>
    <RouterLink v-slot="{ href, navigate }" to="/" custom>
      <t-button tag="a" theme="primary" :href="href" size="large" @click="navigate">{{
        t('ui.backHome')
      }}</t-button>
    </RouterLink>
  </section>
</template>

<style scoped>
.not-found {
  padding-block: 7rem;
}
.not-found h1 {
  margin-block: 1rem;
}
</style>
