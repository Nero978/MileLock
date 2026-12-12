<script setup>
import { storeToRefs } from 'pinia'
import { Button, Dropdown, HeadMenu, Header, MenuItem } from 'tdesign-vue-next'
import { DesktopIcon, MoonIcon, SunnyIcon, TranslateIcon } from 'tdesign-icons-vue-next'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { localeOptions } from '../../i18n/index.js'
import { useDapp } from '../../composables/useDapp.js'
import { useThemeStore } from '../../stores/theme.js'
import { computed } from 'vue'
const { locale, t } = useI18n({ useScope: 'global' })
const { authenticated, signOut } = useDapp()
const themeStore = useThemeStore()
const { setting } = storeToRefs(themeStore)
const { setTheme } = themeStore
const route = useRoute()
const router = useRouter()
const activeMenu = computed(() => {
  if (
    route.name === 'dashboard' ||
    route.path === '/projects' ||
    route.path.startsWith('/projects/')
  )
    return 'workspace'
  return route.name === 'status' ? 'status' : ''
})
const themes = computed(() =>
  ['auto', 'light', 'dark'].map((value) => ({
    value,
    content: t('ui.' + value),
    active: setting.value === value,
  })),
)
const themeIcon = computed(
  () => ({ auto: DesktopIcon, light: SunnyIcon, dark: MoonIcon })[setting.value],
)
const languages = computed(() =>
  localeOptions.map(({ value, label }) => ({
    value,
    content: label,
    active: locale.value === value,
  })),
)
async function logout() {
  await signOut()
  if (!authenticated.value) await router.replace({ name: 'login' })
}
</script>
<template>
  <Header class="site-header" role="banner">
    <nav :aria-label="t('nav.main')">
      <HeadMenu class="site-menu" expand-type="normal" :value="activeMenu">
        <template #logo>
          <RouterLink class="brand" to="/" aria-label="MileLock">
            <img src="/brand/milelock-logo.svg" alt="MileLock" width="153" height="36" />
          </RouterLink>
        </template>

        <MenuItem
          value="workspace"
          to="/dashboard"
          router-link
          :aria-current="activeMenu === 'workspace' ? 'page' : undefined"
        >
          {{ t('work.title') }}
        </MenuItem>
        <MenuItem
          value="status"
          to="/status"
          router-link
          :aria-current="activeMenu === 'status' ? 'page' : undefined"
        >
          {{ t('nav.systemStatus') }}
        </MenuItem>

        <template #operations>
          <Dropdown
            :options="themes"
            trigger="click"
            placement="bottom-right"
            @click="({ value }) => setTheme(value)"
          >
            <Button
              class="preference-button"
              variant="text"
              theme="default"
              shape="square"
              :aria-label="t('ui.theme') + ': ' + t('ui.' + setting)"
              :title="t('ui.theme') + ': ' + t('ui.' + setting)"
            >
              <template #icon><component :is="themeIcon" :size="20" /></template>
            </Button>
          </Dropdown>
          <Dropdown
            :options="languages"
            trigger="click"
            placement="bottom-right"
            @click="({ value }) => (locale = value)"
          >
            <Button
              class="preference-button"
              variant="text"
              theme="default"
              shape="square"
              :aria-label="t('nav.language')"
              :title="t('nav.language')"
            >
              <template #icon><TranslateIcon :size="20" /></template>
            </Button>
          </Dropdown>
          <Button v-if="authenticated" variant="outline" @click="logout">{{
            t('work.auth.signOut')
          }}</Button>
          <Button v-else @click="router.push('/login')">{{ t('home.login') }}</Button>
        </template>
      </HeadMenu>
    </nav>
  </Header>
</template>

<style scoped>
.site-header {
  height: auto;
  border-bottom: 1px solid var(--td-component-border);
  position: sticky;
  top: 0;
  z-index: 100;
  background: var(--td-bg-color-container);
  box-shadow: var(--td-shadow-1);
}
.site-menu :deep(.t-head-menu__inner) {
  align-items: center;
  max-width: 1440px;
  margin-inline: auto;
  padding-inline: clamp(1rem, 3vw, 1.5rem);
  box-sizing: border-box;
}
.site-header .site-menu :deep(.t-menu__logo:not(:empty)) {
  height: auto;
  margin-inline: 0 clamp(1rem, 3vw, 2rem);
}
.site-header .site-menu :deep(.t-menu__logo > .brand) {
  margin: 0;
}
.site-menu :deep(.t-head-menu__inner > .t-menu) {
  margin: 0;
  padding: 0;
}
.site-header .site-menu :deep(.t-menu__operations:not(:empty)) {
  gap: 0.25rem;
  margin: 0;
  height: auto;
  overflow: visible;
  line-height: normal;
}
.brand {
  display: flex;
  flex-shrink: 0;
}
.brand img {
  width: 153px;
  height: 36px;
}
html[theme-mode='dark'] .brand img {
  filter: brightness(1.65) saturate(0.8);
}
.preference-button {
  flex-shrink: 0;
  color: var(--td-text-color-secondary);
}
@media (max-width: 40rem) {
  .site-menu :deep(.t-head-menu__inner) {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    height: auto;
    padding-block: 0.5rem;
    gap: 0.25rem 0.5rem;
  }
  .site-header .site-menu :deep(.t-menu__logo:not(:empty)) {
    margin: 0;
  }
  .site-menu .brand {
    width: min(100%, 8rem);
    min-width: 0;
  }
  .site-menu .brand img {
    width: 100%;
    height: auto;
  }
  .site-header .site-menu :deep(.t-menu__operations:not(:empty)) {
    grid-column: 2;
    grid-row: 1;
  }
  .site-menu :deep(.t-head-menu__inner > .t-menu) {
    grid-column: 1 / -1;
    flex-wrap: wrap;
  }
}
</style>
