<script setup>
import { Button, Card, Tag } from 'tdesign-vue-next'
import { FileSafetyIcon, LockOnIcon, UsergroupIcon } from 'tdesign-icons-vue-next'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'

const { t } = useI18n({ useScope: 'global' })
const router = useRouter()
const features = [
  { title: 'home.feature1Title', description: 'home.feature1Description', icon: LockOnIcon },
  { title: 'home.feature2Title', description: 'home.feature2Description', icon: FileSafetyIcon },
  { title: 'home.feature3Title', description: 'home.feature3Description', icon: UsergroupIcon },
]
const steps = ['home.step1', 'home.step2', 'home.step3']
</script>

<template>
  <div class="landing-page">
    <section class="landing-hero">
      <div class="landing-copy">
        <Tag theme="primary" variant="light">{{ t('home.eyebrow') }}</Tag>
        <h1>{{ t('home.title') }}</h1>
        <p>{{ t('home.description') }}</p>
        <div class="landing-actions">
          <Button theme="primary" @click="router.push('/login')">
            {{ t('home.getStarted') }}
          </Button>
          <Button variant="outline" @click="router.push('/status')">
            {{ t('nav.systemStatus') }}
          </Button>
        </div>
      </div>
      <Card class="landing-summary">
        <div class="summary-icon"><LockOnIcon /></div>
        <h2>{{ t('home.summaryTitle') }}</h2>
        <p>{{ t('home.summaryDescription') }}</p>
        <div class="summary-flow">
          <span>{{ t('home.summaryStep1') }}</span>
          <span aria-hidden="true">→</span>
          <span>{{ t('home.summaryStep2') }}</span>
          <span aria-hidden="true">→</span>
          <span>{{ t('home.summaryStep3') }}</span>
        </div>
      </Card>
    </section>

    <section class="landing-section">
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

    <section class="landing-section process-section">
      <div class="section-heading">
        <h2>{{ t('home.stepsHeading') }}</h2>
      </div>
      <ol class="process-list">
        <li v-for="(step, index) in steps" :key="step">
          <span class="step-number">{{ index + 1 }}</span>
          <span>{{ t(step) }}</span>
        </li>
      </ol>
    </section>
  </div>
</template>
