<script setup>
import { Aside, Content, Layout, Menu, MenuItem } from 'tdesign-vue-next'
import { AddCircleIcon, RootListIcon, WalletIcon } from 'tdesign-icons-vue-next'
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import SiteHeader from '../components/common/SiteHeader.vue'
const { t } = useI18n({ useScope: 'global' })
const route = useRoute()
const activeMenu = computed(() => (route.name === 'project-detail' ? 'projects' : route.name))
</script>
<template>
  <Layout class="app-layout">
    <a class="skip-link" href="#main-content">{{ t('ui.skipContent') }}</a>
    <SiteHeader />
    <Layout class="app-frame">
      <Aside class="app-sidebar">
        <p class="eyebrow">MILELOCK</p>
        <nav :aria-label="t('ui.workspaceNav')">
          <Menu class="workspace-menu" width="100%" :value="activeMenu">
            <MenuItem
              value="projects"
              :to="{ name: 'projects' }"
              router-link
              :aria-current="activeMenu === 'projects' ? 'page' : undefined"
            >
              <template #icon><RootListIcon /></template>
              {{ t('ui.projects') }}
            </MenuItem>
            <MenuItem
              value="project-new"
              :to="{ name: 'project-new' }"
              router-link
              :aria-current="activeMenu === 'project-new' ? 'page' : undefined"
            >
              <template #icon><AddCircleIcon /></template>
              {{ t('work.createProject') }}
            </MenuItem>
            <MenuItem
              value="wallet"
              :to="{ name: 'wallet' }"
              router-link
              :aria-current="activeMenu === 'wallet' ? 'page' : undefined"
            >
              <template #icon><WalletIcon /></template>
              {{ t('wallet.title') }}
            </MenuItem>
          </Menu>
        </nav>
        <div class="network-badge"><span /> Ethereum Sepolia</div>
      </Aside>
      <Content id="main-content" class="app-main" tabindex="-1"><RouterView /></Content>
    </Layout>
  </Layout>
</template>

<style scoped>
.app-layout {
  display: block;
  min-height: 100vh;
  font: inherit;
}
.app-frame {
  display: grid;
  grid-template-columns: 220px minmax(0, 1fr);
  max-width: 1600px;
  font: inherit;
  margin: auto;
}
.app-sidebar {
  position: sticky;
  width: auto;
  background: transparent;
  top: 5.5rem;
  height: calc(100svh - 8rem);
  padding: 2rem 1.25rem;
  box-sizing: border-box;
  border-right: 1px solid var(--td-component-border);
  display: flex;
  flex-direction: column;
  gap: 1rem;
}
.app-sidebar > .eyebrow {
  color: var(--td-text-color-placeholder);
  padding-inline: 0.75rem;
}
.app-sidebar nav {
  min-width: 0;
}
.workspace-menu {
  background: transparent;
}
.workspace-menu :deep(.t-default-menu__inner) {
  border-right: 0;
}
.workspace-menu :deep(.t-menu) {
  padding: 0;
}
.app-main {
  min-width: 0;
  padding: 0 clamp(1rem, 3vw, 3rem) 3rem;
}
.app-main :deep(.intro) {
  margin-block: 2.5rem 2rem;
}
.app-main :deep(.intro h1) {
  font-size: clamp(1.75rem, 3vw, 2.5rem);
}
.network-badge {
  margin-top: auto;
  color: var(--td-text-color-secondary);
  font-size: 0.75rem;
  display: flex;
  gap: 0.5rem;
  align-items: center;
}
.network-badge span {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #2ba471;
  display: inline-block;
}

@media (max-width: 1100px) {
  .app-frame {
    grid-template-columns: 180px minmax(0, 1fr);
  }
}

@media (max-width: 760px) {
  .app-frame {
    display: block;
  }
  .app-sidebar {
    position: static;
    height: auto;
    padding: 0.75rem 1rem;
    border-right: 0;
    border-bottom: 1px solid var(--td-component-border);
  }
  .app-sidebar > .eyebrow,
  .network-badge {
    display: none;
  }
  .workspace-menu :deep(.t-menu) {
    display: flex;
    flex-wrap: wrap;
    gap: 0.25rem;
    overflow: visible;
  }
  .workspace-menu :deep(.t-menu > .t-menu__item) {
    margin-top: 0;
    flex-shrink: 0;
  }
}
</style>
