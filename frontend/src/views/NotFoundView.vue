<script setup>
import { Button, Text, Title, Paragraph } from 'tdesign-vue-next'
import { useI18n } from 'vue-i18n'
const { t } = useI18n({ useScope: 'global' })
</script>
<template>
  <section class="not-found shell">
    <p class="eyebrow"><Text strong theme="secondary">404</Text></p>
    <Title level="h1">{{ t('ui.notFound') }}</Title>
    <Paragraph>{{ t('ui.notFoundDescription') }}</Paragraph>
    <RouterLink v-slot="{ href, navigate }" to="/" custom>
      <Button tag="a" theme="primary" :href="href" size="large" @click="navigate">{{
        t('ui.backHome')
      }}</Button>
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
