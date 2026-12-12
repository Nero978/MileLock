<script setup>
import { computed } from 'vue'
import { Button } from 'tdesign-vue-next'
import { MenuFoldIcon, MenuUnfoldIcon } from 'tdesign-icons-vue-next'
import { useI18n } from 'vue-i18n'
import { useSidebarStore } from '../../stores/sidebar.js'

const { t } = useI18n({ useScope: 'global' })
const sidebar = useSidebarStore()
const expanded = computed(() => (sidebar.isMobile ? sidebar.mobileOpen : !sidebar.collapsed))
const label = computed(() => t(expanded.value ? 'ui.closeSidebar' : 'ui.openSidebar'))
</script>

<template>
  <Button
    theme="default"
    variant="text"
    shape="square"
    :aria-label="label"
    :title="label"
    :aria-expanded="expanded"
    :aria-controls="sidebar.isMobile ? 'workspace-mobile-navigation' : 'workspace-navigation'"
    @click="sidebar.toggle"
  >
    <template #icon><MenuFoldIcon v-if="expanded" /><MenuUnfoldIcon v-else /></template>
  </Button>
</template>
