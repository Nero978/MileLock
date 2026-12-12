<script setup>
import { Aside, Content, Drawer, Layout } from 'tdesign-vue-next'
import { onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import SiteHeader from '../components/common/SiteHeader.vue'
import SidebarToggle from '../components/common/SidebarToggle.vue'
import WorkspaceSidebar from '../components/common/WorkspaceSidebar.vue'
import { useSidebarStore } from '../stores/sidebar.js'

const { t } = useI18n({ useScope: 'global' })
const route = useRoute()
const sidebar = useSidebarStore()
const mainContent = ref(null)
sidebar.initialize()
watch(() => route.fullPath, sidebar.closeMobile)
watch(
  () => route.path,
  () => mainContent.value?.$el?.scrollTo({ top: 0 }),
  { flush: 'post' },
)
onUnmounted(sidebar.closeMobile)
</script>

<template>
  <Layout class="app-layout">
    <a class="skip-link" href="#main-content">{{ t('ui.skipContent') }}</a>
    <SiteHeader />
    <Layout class="app-frame">
      <Aside v-if="!sidebar.isMobile && !sidebar.collapsed" class="app-sidebar" width="232px">
        <div class="sidebar-toolbar"><SidebarToggle /><span class="eyebrow">MILELOCK</span></div>
        <WorkspaceSidebar id="workspace-navigation" />
      </Aside>
      <Drawer
        v-if="sidebar.isMobile"
        :visible="sidebar.mobileOpen"
        :header="t('ui.workspaceNav')"
        :footer="false"
        :close-btn="true"
        size="min(280px, 85vw)"
        placement="left"
        :close-on-esc-keydown="true"
        :close-on-overlay-click="true"
        :prevent-scroll-through="true"
        @close="sidebar.closeMobile"
      >
        <WorkspaceSidebar id="workspace-mobile-navigation" @navigate="sidebar.closeMobile" />
      </Drawer>
      <Content id="main-content" ref="mainContent" class="app-main" tabindex="-1">
        <div v-if="sidebar.isMobile || sidebar.collapsed" class="content-toolbar">
          <SidebarToggle />
        </div>
        <RouterView />
      </Content>
    </Layout>
  </Layout>
</template>

<style scoped>
.app-layout {
  height: 100svh;
  min-height: 0;
  overflow: hidden;
  font: inherit;
  background: var(--td-bg-color-container);
}
.app-frame {
  flex: 1;
  min-height: 0;
  font: inherit;
}
.app-sidebar {
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  min-height: 0;
  border-right: 1px solid var(--td-component-border);
  background: var(--td-bg-color-container);
}
.sidebar-toolbar {
  display: flex;
  gap: 0.75rem;
  align-items: center;
  padding: 0.75rem 1rem;
  color: var(--td-text-color-placeholder);
}
.app-sidebar :deep(.workspace-navigation) {
  flex: 1;
}
.app-main {
  min-width: 0;
  min-height: 0;
  overflow-y: auto;
  background: var(--td-bg-color-container);
  padding: 0 clamp(1rem, 3vw, 3rem) 3rem;
}
.content-toolbar {
  position: sticky;
  top: 0;
  z-index: 5;
  padding-block: 0.75rem;
  background: var(--td-bg-color-container);
}
.app-main :deep(.intro) {
  margin-block: 2.5rem 2rem;
}
.app-main :deep(.intro h1) {
  font-size: clamp(1.75rem, 3vw, 2.5rem);
}
</style>
