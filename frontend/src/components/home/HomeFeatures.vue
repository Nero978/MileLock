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

<style scoped>
.landing-section {
  padding-block: 4rem;
}
.feature-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1rem;
}
.feature-card {
  min-height: 12rem;
  padding: 1.25rem;
  border: 1px solid var(--td-component-border);
  background: var(--td-bg-color-container);
  border-radius: var(--td-radius-extraLarge);
}
.feature-icon {
  color: var(--td-brand-color);
  font-size: 1.75rem;
}
.feature-card h3 {
  margin-block: 1rem 0.5rem;
}
.feature-card > p {
  margin: 0;
  color: var(--td-text-color-secondary);
  line-height: 1.7;
}

@media (max-width: 760px) {
  .landing-section {
    padding-block: 2.5rem;
  }
}

@media (max-width: 44rem) {
  .feature-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
