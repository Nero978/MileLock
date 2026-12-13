<script setup>
import SiteHeader from '@/components/common/SiteHeader.vue'
import SkipLink from '@/components/common/SkipLink.vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
const { t } = useI18n({ useScope: 'global' })
const route = useRoute()
</script>
<template>
  <t-layout class="web-layout">
    <SkipLink />
    <SiteHeader />
    <t-content id="main-content" tabindex="-1" :class="{ 'login-content': route.name === 'login' }">
      <RouterView />
    </t-content>
    <div class="site-footer-wrapper">
      <t-footer class="site-footer shell" role="contentinfo">
        <div>
          <strong>MileLock</strong>
          <p>{{ t('home.summaryTitle') }}</p>
        </div>
        <nav :aria-label="t('ui.footer')">
          <RouterLink v-slot="{ href, navigate }" to="/projects" custom>
            <t-link theme="primary" :href="href" @click="navigate">{{ t('work.title') }}</t-link>
          </RouterLink>
          <RouterLink v-slot="{ href, navigate }" to="/status" custom>
            <t-link theme="primary" :href="href" @click="navigate">{{
              t('nav.systemStatus')
            }}</t-link>
          </RouterLink>
        </nav>
        <small>© {{ new Date().getFullYear() }} MileLock</small>
      </t-footer>
    </div>
  </t-layout>
</template>

<style scoped>
.login-content {
  display: flex;
  flex-direction: column;
}
.site-footer-wrapper {
  margin-top: auto;
  background-color: var(--td-bg-color-container);
  border-top: 1px solid var(--td-component-border);
  width: 100%;
}
.web-layout {
  min-height: 100svh;
  font: inherit;
}
.site-footer {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 2rem;
  padding: 2rem 0;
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

@media (max-width: 768px) {
  .site-footer {
    gap: 1rem;
  }
  .site-footer small {
    width: 100%;
  }
}
</style>
