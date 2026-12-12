<script setup>
import { Content, Footer, Layout, Link } from 'tdesign-vue-next'
import SiteHeader from '../components/common/SiteHeader.vue'
import SkipLink from '../components/common/SkipLink.vue'
import { useI18n } from 'vue-i18n'
const { t } = useI18n({ useScope: 'global' })
</script>
<template>
  <Layout class="web-layout">
    <SkipLink />
    <SiteHeader />
    <Content id="main-content" tabindex="-1"><RouterView /></Content>
    <Footer class="site-footer shell" role="contentinfo">
      <div>
        <strong>MileLock</strong>
        <p>{{ t('home.summaryTitle') }}</p>
      </div>
      <nav :aria-label="t('ui.footer')">
        <RouterLink v-slot="{ href, navigate }" to="/projects" custom>
          <Link theme="primary" :href="href" @click="navigate">{{ t('work.title') }}</Link>
        </RouterLink>
        <RouterLink v-slot="{ href, navigate }" to="/status" custom>
          <Link theme="primary" :href="href" @click="navigate">{{ t('nav.systemStatus') }}</Link>
        </RouterLink>
      </nav>
      <small>© {{ new Date().getFullYear() }} MileLock</small>
    </Footer>
  </Layout>
</template>

<style scoped>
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
