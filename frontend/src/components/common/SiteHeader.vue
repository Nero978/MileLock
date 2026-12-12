<script setup>
import { storeToRefs } from 'pinia'
import {
  CopyIcon,
  DesktopIcon,
  JumpIcon,
  LogoutIcon,
  MoonIcon,
  SunnyIcon,
  UserIcon,
  WalletIcon,
} from 'tdesign-icons-vue-next'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { localeOptions } from '../../i18n/index.js'
import { useDapp } from '../../composables/useDapp.js'
import { useThemeStore } from '../../stores/theme.js'
import { shortAddress, copyAddress } from '../../utils/address.js'
import { explorer } from '../../contracts/milelock.js'
import { sessionUser } from '../../api/session.js'
import { computed, h, ref } from 'vue'
const { locale, t } = useI18n({ useScope: 'global' })
const mobileNav = ref(false)
const { authenticated, onSepolia, walletMatchesSession, signOut } = useDapp()
const themeStore = useThemeStore()
const { setting } = storeToRefs(themeStore)
const { setTheme } = themeStore
const route = useRoute()
const router = useRouter()
const activeMenu = computed(() => {
  if (route.meta.requiresAuth) return 'workspace'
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
const address = computed(() => sessionUser.value?.wallet_address)
const walletMenu = computed(() => [
  { value: 'wallet', content: t('wallet.title'), prefixIcon: () => h(WalletIcon) },
  { value: 'copy', content: t('ui.copy'), prefixIcon: () => h(CopyIcon) },
  { value: 'explore', content: t('ui.explore'), prefixIcon: () => h(JumpIcon), divider: true },
  {
    value: 'logout',
    content: t('work.auth.signOut'),
    prefixIcon: () => h(LogoutIcon),
    theme: 'error',
  },
])
function walletAction({ value }) {
  if (value === 'wallet') return router.push('/wallet')
  if (value === 'copy') return copyAddress(address.value, t)
  if (value === 'explore')
    return window.open(explorer + '/address/' + address.value, '_blank', 'noopener,noreferrer')
  if (value === 'logout') return logout()
}
async function logout() {
  await signOut()
  if (!authenticated.value) await router.replace({ name: 'login' })
}
</script>
<template>
  <t-header class="site-header" role="banner">
    <nav :aria-label="t('nav.main')">
      <t-head-menu class="site-menu" expand-type="normal" :value="activeMenu">
        <template #logo>
          <slot name="navigation">
            <t-button
              class="mobile-nav"
              variant="text"
              shape="square"
              :aria-label="t('nav.main')"
              @click="mobileNav = true"
              ><template #icon><MenuUnfoldIcon /></template
            ></t-button>
          </slot>
          <RouterLink class="brand" to="/" aria-label="MileLock">
            <img src="/brand/milelock-logo.svg" alt="MileLock" width="153" height="36" />
          </RouterLink>
        </template>

        <t-menu-item
          value="workspace"
          to="/dashboard"
          router-link
          :aria-current="activeMenu === 'workspace' ? 'page' : undefined"
        >
          {{ t('work.title') }}
        </t-menu-item>
        <t-menu-item
          value="status"
          to="/status"
          router-link
          :aria-current="activeMenu === 'status' ? 'page' : undefined"
        >
          {{ t('nav.systemStatus') }}
        </t-menu-item>

        <template #operations>
          <t-dropdown
            :options="themes"
            trigger="click"
            placement="bottom-right"
            @click="({ value }) => setTheme(value)"
          >
            <t-button
              class="preference-button"
              variant="text"
              theme="default"
              shape="square"
              :aria-label="t('ui.theme') + ': ' + t('ui.' + setting)"
              :title="t('ui.theme') + ': ' + t('ui.' + setting)"
            >
              <template #icon><component :is="themeIcon" size="20" /></template>
            </t-button>
          </t-dropdown>
          <t-dropdown
            :options="languages"
            trigger="click"
            placement="bottom-right"
            @click="({ value }) => (locale = value)"
          >
            <t-button
              class="preference-button"
              variant="text"
              theme="default"
              shape="square"
              :aria-label="t('nav.language')"
              :title="t('nav.language')"
            >
              <template #icon><TranslateIcon size="20" /></template>
            </t-button>
          </t-dropdown>
          <template v-if="authenticated && address">
            <t-tag
              v-if="walletMatchesSession && onSepolia"
              class="network"
              theme="success"
              variant="light"
              >Sepolia</t-tag
            >
            <t-dropdown
              :options="walletMenu"
              :min-column-width="216"
              :max-column-width="260"
              trigger="click"
              placement="bottom-right"
              @click="walletAction"
            >
              <t-avatar
                shape="circle"
                size="32px"
                class="wallet-avatar"
                role="button"
                tabindex="0"
                aria-haspopup="menu"
                :title="shortAddress(address)"
                :aria-label="t('wallet.title') + ' ' + address"
                @keydown.enter.prevent="$event.currentTarget.click()"
                @keydown.space.prevent="$event.currentTarget.click()"
              >
                <template #icon><UserIcon size="20" /></template>
              </t-avatar>
            </t-dropdown>
          </template>
          <t-button v-else @click="router.push('/login')">{{ t('home.login') }}</t-button>
        </template>
      </t-head-menu>
    </nav>
  </t-header>
  <t-drawer
    v-if="!$slots.navigation"
    v-model:visible="mobileNav"
    placement="left"
    :header="t('nav.main')"
    :footer="false"
    size="min(280px,85vw)"
  >
    <t-menu :value="activeMenu" width="100%" @change="mobileNav = false">
      <t-menu-item value="workspace" router-link to="/dashboard">{{ t('work.title') }}</t-menu-item>
      <t-menu-item value="status" router-link to="/status">{{ t('nav.systemStatus') }}</t-menu-item>
    </t-menu></t-drawer
  >
</template>

<style scoped>
.wallet-avatar {
  cursor: pointer;
}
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
.mobile-nav {
  display: none;
}
@media (max-width: 960px) {
  .network {
    display: none;
  }
}
@media (max-width: 768px) {
  .mobile-nav {
    display: inline-flex;
  }
  .site-menu :deep(.t-head-menu__inner) {
    padding-inline: 8px;
    gap: 4px;
  }
  .site-header .site-menu :deep(.t-menu__logo:not(:empty)) {
    margin: 0;
    min-width: 0;
    flex: 1;
  }
  .site-menu :deep(.t-head-menu__inner > .t-menu) {
    display: none;
  }
  .site-menu .brand {
    min-width: 0;
    flex-shrink: 1;
  }
  .site-menu .brand img {
    max-width: 100%;
    width: 112px;
    height: auto;
  }
  .site-header .site-menu :deep(.t-menu__operations:not(:empty)) {
    flex-shrink: 0;
    gap: 0;
  }
}
</style>
