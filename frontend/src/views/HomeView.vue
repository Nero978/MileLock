<script setup>
import HomeHero from '../components/home/HomeHero.vue'
import HomeFeatures from '../components/home/HomeFeatures.vue'
import HomeProcess from '../components/home/HomeProcess.vue'
import { useI18n } from 'vue-i18n'
const { t } = useI18n({ useScope: 'global' })
</script>
<template>
  <div class="landing-page">
    <HomeHero />
    <HomeFeatures />
    <HomeProcess />
    <section class="home-cta shell">
      <p class="eyebrow">MILELOCK</p>
      <h2>{{ t('home.summaryTitle') }}</h2>
      <p>{{ t('home.summaryDescription') }}</p>
      <RouterLink class="primary-link" to="/projects">{{ t('work.openWorkspace') }} →</RouterLink>
    </section>
  </div>
</template>

<style scoped>
.landing-page {
  padding-bottom: 4rem;
}
.landing-page :deep(.section-heading) {
  max-width: 42rem;
  margin-bottom: 1.5rem;
}
.landing-page :deep(.section-heading h2) {
  margin: 0;
  font-size: clamp(1.5rem, 3vw, 2rem);
  letter-spacing: -0.025em;
}
.landing-page :deep(.section-heading > p) {
  color: var(--td-text-color-secondary);
  line-height: 1.7;
}
.home-cta {
  text-align: center;
  padding-block: 5rem 1rem;
  max-width: 46rem;
}
.home-cta h2 {
  font-size: clamp(1.75rem, 4vw, 2.75rem);
  letter-spacing: -0.04em;
}
.home-cta > p {
  color: var(--td-text-color-secondary);
  line-height: 1.7;
}
.home-cta .primary-link {
  margin-top: 1rem;
}
</style>
