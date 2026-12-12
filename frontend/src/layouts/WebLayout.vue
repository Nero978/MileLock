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
      <small>© {{ new Date().getFullYear() }} MileLock</small>
    </footer>
  </div>
</template>

<style scoped>
.web-layout {
  min-height: 100svh;
  display: flex;
  flex-direction: column;
}
.web-layout > main {
  flex: 1;
}
.site-footer {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 2rem;
  padding-block: 2rem;
  border-top: 1px solid var(--td-component-border);
  color: var(--td-text-color-secondary);
}
.site-footer strong {
  color: var(--td-text-color-primary);
  font-size: 1.25rem;
}
.site-footer nav {
  display: flex;
  gap: 1.5rem;
}

@media (max-width: 760px) {
  .site-footer {
    gap: 1rem;
  }
  .site-footer small {
    width: 100%;
  }
}
</style>
