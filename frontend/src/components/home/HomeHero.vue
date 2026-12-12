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

<style scoped>
.hero-section {
  --ml-hero-text: #f5f8ff;
  --ml-hero-muted: #c1cfe4;
  background:
    linear-gradient(90deg, rgb(3 13 26 / 82%), rgb(3 13 26 / 46%)),
    url('../../assets/images/hero.png') center / cover;
  color: var(--ml-hero-text);
}

.landing-hero {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(18rem, 0.85fr);
  align-items: center;
  gap: clamp(2rem, 6vw, 5rem);
  padding-block: clamp(3rem, 9vw, 7rem);
  min-height: 38rem;
  box-sizing: border-box;
}
.landing-copy h1 {
  max-width: 14ch;
  margin: 1rem 0;
  font-size: clamp(2.5rem, 6vw, 4.5rem);
  letter-spacing: -0.05em;
  line-height: 1.05;
}
.landing-copy > p,
.landing-summary > p {
  color: var(--ml-hero-muted);
  line-height: 1.7;
}
.landing-copy > p {
  max-width: 38rem;
  font-size: 1.125rem;
}
.landing-copy > .eyebrow {
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #9fc3ff;
}
.landing-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-top: 1.5rem;
}
.landing-summary {
  padding: clamp(1.25rem, 3vw, 2rem);
  border: 1px solid rgb(186 210 255 / 24%);
  border-radius: 1rem;
  background: rgb(9 23 42 / 82%);
  box-shadow: 0 24px 80px rgb(0 0 0 / 24%);
  backdrop-filter: blur(12px);
}
.landing-summary h2 {
  margin: 1.25rem 0 0;
  font-size: clamp(1.5rem, 3vw, 2rem);
  letter-spacing: -0.025em;
}
.visual-label {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.75rem;
  color: var(--ml-hero-muted);
  margin-bottom: 2rem;
}
.pulse-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #2ba471;
  display: inline-block;
}
.summary-icon {
  display: grid;
  width: 3rem;
  height: 3rem;
  place-items: center;
  color: #a3c5ff;
  background: rgb(104 158 255 / 15%);
  border-radius: 0.875rem;
  font-size: 1.5rem;
}
.summary-flow {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-top: 1.5rem;
  padding: 1rem;
  color: #c3d8ff;
  background: rgb(104 158 255 / 12%);
  border-radius: 0.75rem;
  font-size: 0.875rem;
  font-weight: 650;
}
.hero-section :deep(.t-button--variant-outline) {
  color: var(--ml-hero-text);
  border-color: rgb(193 207 228 / 60%);
  background: rgb(9 23 42 / 50%);
}

@media (max-width: 768px) {
  .landing-hero {
    grid-template-columns: minmax(0, 1fr);
    min-height: auto;
    padding-block: 3rem;
  }
  .landing-copy h1 {
    font-size: clamp(2.5rem, 10vw, 4rem);
  }
}
</style>
