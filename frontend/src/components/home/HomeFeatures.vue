<script setup>
import { Card } from 'tdesign-vue-next'
import { FileSafetyIcon, LockOnIcon, UsergroupIcon } from 'tdesign-icons-vue-next'
import { useI18n } from 'vue-i18n'
const { t } = useI18n({ useScope: 'global' })
const features = [
  { title: 'home.feature1Title', description: 'home.feature1Description', icon: LockOnIcon },
  { title: 'home.feature2Title', description: 'home.feature2Description', icon: FileSafetyIcon },
  { title: 'home.feature3Title', description: 'home.feature3Description', icon: UsergroupIcon },
]
</script>
<template>
  <section class="landing-section shell">
    <div class="section-heading">
      <h2>{{ t('home.featureHeading') }}</h2>
      <p>{{ t('home.featureDescription') }}</p>
    </div>
    <div class="feature-grid">
      <Card v-for="feature in features" :key="feature.title" class="feature-card">
        <component :is="feature.icon" class="feature-icon" aria-hidden="true" />
        <h3>{{ t(feature.title) }}</h3>
        <p>{{ t(feature.description) }}</p>
      </Card>
    </div>
  </section>
</template>
