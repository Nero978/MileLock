<script setup>
import { Button, Dropdown, HeadMenu, MenuItem } from 'tdesign-vue-next'
import { DesktopIcon, MoonIcon, SunnyIcon, TranslateIcon } from 'tdesign-icons-vue-next'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { localeOptions } from '../../i18n/index.js'
import { useDapp } from '../../workspace/useDapp.js'
import { useTheme } from '../../composables/useTheme.js'
import { computed } from 'vue'
const { locale, t } = useI18n({ useScope: 'global' })
const { authenticated, signOut } = useDapp()
const { setting, setTheme } = useTheme()
const route = useRoute()
const router = useRouter()
const activeMenu = computed(() => {
  if (route.path === '/projects' || route.path.startsWith('/projects/')) return 'projects'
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
  <header class="site-header">
    <nav :aria-label="t('nav.main')">
      <HeadMenu class="site-menu" expand-type="normal" :value="activeMenu">
        <template #logo>
          <RouterLink class="brand" to="/" aria-label="MileLock">
            <img src="/brand/milelock-logo.svg" alt="MileLock" width="153" height="36" />
          </RouterLink>
        </template>

        <MenuItem
          value="projects"
          to="/projects"
          router-link
          :aria-current="activeMenu === 'projects' ? 'page' : undefined"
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
  </header>
</template>
