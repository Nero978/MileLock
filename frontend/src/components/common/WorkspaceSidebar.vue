<script setup>
import { computed } from 'vue'
import { Menu, MenuItem } from 'tdesign-vue-next'
import { AddCircleIcon, RootListIcon, WalletIcon } from 'tdesign-icons-vue-next'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'

const emit = defineEmits(['navigate'])
const { t } = useI18n({ useScope: 'global' })
const route = useRoute()
const activeMenu = computed(() => (route.name === 'project-detail' ? 'projects' : route.name))
const items = computed(() => [
  { name: 'projects', label: t('ui.projects'), icon: RootListIcon },
  { name: 'project-new', label: t('work.createProject'), icon: AddCircleIcon },
  { name: 'wallet', label: t('wallet.title'), icon: WalletIcon },
])
</script>

<template>
  <nav class="workspace-navigation" :aria-label="t('ui.workspaceNav')">
    <Menu class="workspace-menu" width="100%" :value="activeMenu">
      <MenuItem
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
      </MenuItem>
      <template #operations>
        <div class="network-badge"><span /> Ethereum Sepolia</div>
      </template>
    </Menu>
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
.network-badge {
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
  background: var(--td-success-color);
  display: inline-block;
}
</style>
