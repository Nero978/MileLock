<script setup>
import { computed } from 'vue'
import { useSidebarStore } from '@/stores/sidebar.js'
import {
  InfoCircleIcon,
  AddCircleIcon,
  DashboardIcon,
  RootListIcon,
  UserIcon,
  WalletIcon,
} from 'tdesign-icons-vue-next'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'

const emit = defineEmits(['navigate'])
const { t } = useI18n({ useScope: 'global' })
const route = useRoute()
const activeMenu = computed(() =>
  ['project-detail', 'milestone-detail'].includes(route.name) ? 'projects' : route.name,
)
const sidebar = useSidebarStore()
const items = computed(() => [
  { name: 'dashboard', label: t('dashboard.title'), icon: DashboardIcon },
  { name: 'projects', label: t('ui.projects'), icon: RootListIcon },
  { name: 'project-new', label: t('work.createProject'), icon: AddCircleIcon },
  { name: 'funds', label: t('funds.title'), icon: WalletIcon },
  { name: 'profile', label: t('profile.title'), icon: UserIcon },
  ...(sidebar.isMobile
    ? [{ name: 'status', label: t('nav.systemStatus'), icon: InfoCircleIcon }]
    : []),
])
</script>

<template>
  <nav class="workspace-navigation" :aria-label="t('ui.workspaceNav')">
    <t-menu class="workspace-menu" width="100%" :value="activeMenu">
      <t-menu-item
        v-for="item in items"
        :key="item.name"
        :value="item.name"
        :to="{ name: item.name }"
        router-link
        :aria-current="activeMenu === item.name ? 'page' : undefined"
        @click="emit('navigate')"
      >
        <template #icon><component :is="item.icon" /></template>
        {{ item.label }}
      </t-menu-item>
    </t-menu>
  </nav>
</template>

<style scoped>
.workspace-navigation {
  height: 100%;
  min-height: 0;
}
.workspace-menu {
  height: 100%;
  background: var(--td-bg-color-container);
}
.workspace-menu :deep(.t-default-menu__inner) {
  border-right: 0;
}
</style>
