<script setup>
import { Button } from 'tdesign-vue-next'
import { LockOnIcon } from 'tdesign-icons-vue-next'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
const { t } = useI18n({ useScope: 'global' })
const router = useRouter()
</script>
<template>
  <section class="hero-section">
    <div class="shell landing-hero">
      <div class="landing-copy">
        <p class="eyebrow">{{ t('home.eyebrow') }}</p>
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
      <div class="landing-summary">
        <div class="visual-label"><span class="pulse-dot" /> {{ t('ui.escrowFlow') }}</div>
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
      </div>
    </div>
  </section>
</template>
