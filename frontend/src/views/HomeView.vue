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
