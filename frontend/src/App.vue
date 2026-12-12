<script setup>
import { ConfigProvider, MessagePlugin } from 'tdesign-vue-next'
import enUS from 'tdesign-vue-next/es/locale/en_US.mjs'
import zhCN from 'tdesign-vue-next/es/locale/zh_CN.mjs'
import zhTW from 'tdesign-vue-next/es/locale/zh_TW.mjs'
import { watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { provideDapp } from './composables/useDapp.js'

const { walletMessage } = provideDapp()
const { locale, t } = useI18n({ useScope: 'global' })
const componentLocales = { 'zh-CN': zhCN, 'zh-TW': zhTW, en: enUS }
watch(walletMessage, (message) => {
  if (message) MessagePlugin.warning(t(message))
})
</script>

<template>
  <ConfigProvider :global-config="componentLocales[locale]">
    <RouterView />
  </ConfigProvider>
</template>
