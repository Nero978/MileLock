<script setup>
import {
  ConfigProvider,
  Content,
  HeadMenu,
  Header,
  Layout,
  MessagePlugin,
  MenuItem,
  Select,
} from 'tdesign-vue-next'
import enUS from 'tdesign-vue-next/es/locale/en_US.mjs'
import zhCN from 'tdesign-vue-next/es/locale/zh_CN.mjs'
import zhTW from 'tdesign-vue-next/es/locale/zh_TW.mjs'
import { computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { localeOptions } from './i18n.js'
import { provideDapp } from './workspace/useDapp.js'

const { authenticated, signOut, walletMessage } = provideDapp()

const { locale, t } = useI18n({ useScope: 'global' })
const router = useRouter()
const route = useRoute()
const currentMenuValue = computed(() =>
  ['projects', 'status', 'login'].includes(route.name) ? route.name : '',
)
const componentLocales = { 'zh-CN': zhCN, 'zh-TW': zhTW, en: enUS }

watch(walletMessage, (message) => {
  if (message) MessagePlugin.warning(t(message))
})

async function handleSignOut() {
  await signOut()
  if (!authenticated.value) await router.replace({ name: 'login' })
}
</script>

<template>
  <ConfigProvider :global-config="componentLocales[locale]">
    <Layout class="app-layout">
      <Header class="site-header">
        <nav :aria-label="t('nav.main')" class="shell navigation">
          <RouterLink class="brand" to="/" aria-label="MileLock">
            <img src="/brand/milelock-logo.svg" alt="MileLock" width="153" height="36" />
          </RouterLink>
          <div class="navigation-actions">
            <HeadMenu class="site-menu" :value="currentMenuValue" theme="light">
              <MenuItem value="projects" :to="{ name: 'projects' }" router-link>
                {{ t('work.title') }}
              </MenuItem>
              <MenuItem value="status" :to="{ name: 'status' }" router-link>
                {{ t('nav.systemStatus') }}
              </MenuItem>
              <MenuItem v-if="!authenticated" value="login" :to="{ name: 'login' }" router-link>
                {{ t('home.login') }}
              </MenuItem>
              <MenuItem v-else value="logout" @click="handleSignOut">
                {{ t('work.auth.signOut') }}
              </MenuItem>
            </HeadMenu>
            <Select
              v-model="locale"
              class="language-picker"
              :aria-label="t('nav.language')"
              :options="localeOptions"
            />
          </div>
        </nav>
      </Header>
      <Content class="site-content">
        <div class="shell">
          <RouterView />
        </div>
      </Content>
    </Layout>
  </ConfigProvider>
</template>
