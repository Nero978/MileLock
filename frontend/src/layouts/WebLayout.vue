<script setup>
import SiteHeader from '../components/common/SiteHeader.vue'
import { useI18n } from 'vue-i18n'
const { t } = useI18n({ useScope: 'global' })
</script>
<template>
  <div class="web-layout">
    <a class="skip-link" href="#main-content">{{ t('ui.skipContent') }}</a>
    <SiteHeader />
    <main id="main-content" tabindex="-1"><RouterView /></main>
    <footer class="site-footer shell">
      <div>
        <strong>MileLock</strong>
        <p>{{ t('home.summaryTitle') }}</p>
      </div>
      <nav :aria-label="t('ui.footer')">
        <RouterLink to="/projects">{{ t('work.title') }}</RouterLink>
        <RouterLink to="/status">{{ t('nav.systemStatus') }}</RouterLink>
      </nav>
      <small>© {{ new Date().getFullYear() }} MileLock · Ethereum Sepolia</small>
    </footer>
  </div>
</template>
