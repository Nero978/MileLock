<script setup>
import { ConfigProvider } from 'tdesign-vue-next'
import enUS from 'tdesign-vue-next/es/locale/en_US.mjs'
import zhCN from 'tdesign-vue-next/es/locale/zh_CN.mjs'
import zhTW from 'tdesign-vue-next/es/locale/zh_TW.mjs'
import { useI18n } from 'vue-i18n'
import { localeOptions } from './i18n.js'

const { locale, t } = useI18n({ useScope: 'global' })
const componentLocales = { 'zh-CN': zhCN, 'zh-TW': zhTW, en: enUS }
</script>

<template>
  <ConfigProvider :global-config="componentLocales[locale]">
    <header class="site-header">
      <nav :aria-label="t('nav.main')" class="shell navigation">
        <RouterLink class="brand" to="/">MileLock</RouterLink>
        <div class="navigation-actions">
          <RouterLink to="/status">{{ t('nav.systemStatus') }}</RouterLink>
          <label class="language-picker">
            <span>{{ t('nav.language') }}</span>
            <select v-model="locale">
              <option
                v-for="option in localeOptions"
                :key="option.value"
                :value="option.value"
                :lang="option.value"
              >
                {{ option.label }}
              </option>
            </select>
          </label>
        </div>
      </nav>
    </header>
    <main class="shell">
      <RouterView />
    </main>
  </ConfigProvider>
</template>
