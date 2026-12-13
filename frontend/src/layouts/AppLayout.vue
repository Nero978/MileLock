<script setup>
import { onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import SiteHeader from '@/components/common/SiteHeader.vue'
import SkipLink from '@/components/common/SkipLink.vue'
import SidebarToggle from '@/components/common/SidebarToggle.vue'
import WorkspaceSidebar from '@/components/common/WorkspaceSidebar.vue'
import { useSidebarStore } from '@/stores/sidebar.js'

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
  <t-layout class="app-layout">
    <SkipLink />
    <SiteHeader
      ><template #navigation><SidebarToggle /></template
    ></SiteHeader>
    <t-layout class="app-frame">
      <t-aside
        v-if="!sidebar.isMobile"
        class="app-sidebar"
        :inert="sidebar.collapsed"
        :width="sidebar.collapsed ? '0px' : '232px'"
      >
        <WorkspaceSidebar id="workspace-navigation" />
      </t-aside>
      <t-drawer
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
      </t-drawer>
      <t-content id="main-content" ref="mainContent" class="app-main" tabindex="-1">
        <RouterView />
      </t-content>
    </t-layout>
  </t-layout>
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
  flex-shrink: 0;
  min-width: 0;
  overflow: hidden;
  transition: width 240ms cubic-bezier(0.2, 0, 0, 1);
}
.app-sidebar :deep(.workspace-navigation) {
  box-sizing: border-box;
  width: 232px;
  padding-top: 12px;
  background: var(--td-bg-color-container);
  border-right: 1px solid var(--td-component-border);
  transition:
    transform 240ms cubic-bezier(0.2, 0, 0, 1),
    opacity 160ms ease;
}
.app-sidebar[inert] :deep(.workspace-navigation) {
  transform: translateX(-100%);
  opacity: 0;
}
@media (prefers-reduced-motion: reduce) {
  .app-sidebar,
  .app-sidebar :deep(.workspace-navigation) {
    transition: none;
  }
}
.app-main {
  min-width: 0;
  min-height: 0;
  overflow-y: auto;
  background: var(--td-bg-color-page);
  padding: 0 clamp(1rem, 3vw, 3rem) 3rem;
}
</style>
