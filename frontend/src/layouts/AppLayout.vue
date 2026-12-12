<script setup>
import { useI18n } from 'vue-i18n'
import SiteHeader from '../components/common/SiteHeader.vue'
const { t } = useI18n({ useScope: 'global' })
</script>
<template>
  <div class="app-layout">
    <a class="skip-link" href="#main-content">{{ t('ui.skipContent') }}</a>
    <SiteHeader />
    <div class="app-frame">
      <aside class="app-sidebar">
        <p class="eyebrow">MILELOCK</p>
        <nav :aria-label="t('ui.workspaceNav')">
          <RouterLink
            to="/projects"
            :class="{ selected: ['projects', 'project-detail'].includes($route.name) }"
            >{{ t('ui.projects') }}</RouterLink
          >
          <RouterLink to="/projects/new">{{ t('work.createProject') }}</RouterLink>
          <RouterLink to="/wallet">{{ t('wallet.title') }}</RouterLink>
        </nav>
        <div class="network-badge"><span /> Ethereum Sepolia</div>
      </aside>
      <main id="main-content" class="app-main" tabindex="-1"><RouterView /></main>
    </div>
  </div>
</template>
