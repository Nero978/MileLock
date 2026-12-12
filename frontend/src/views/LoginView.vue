<script setup>
import { MessagePlugin } from 'tdesign-vue-next'
import { computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import WalletCard from '../workspace/WalletCard.vue'
import { useDapp } from '../workspace/useDapp.js'

const { t } = useI18n({ useScope: 'global' })
const route = useRoute()
const router = useRouter()
const { authenticated } = useDapp()
const redirectTo = computed(() => {
  const redirect = route.query.redirect
  return typeof redirect === 'string' && redirect.startsWith('/') && !redirect.startsWith('//')
    ? redirect
    : '/projects'
})

watch(
  authenticated,
  (isAuthenticated) => {
    if (isAuthenticated) void router.replace(redirectTo.value)
  },
  { immediate: true },
)

watch(
  () => route.query.authError,
  (error) => {
    if (error === 'unavailable') MessagePlugin.warning(t('login.unavailable'))
  },
  { immediate: true },
)
</script>

<template>
  <section class="auth-page">
    <div class="auth-story">
      <img src="/brand/milelock-icon.svg" alt="" width="72" height="72" />
      <p class="eyebrow">MILELOCK · SEPOLIA</p>
      <h2>{{ t('home.summaryTitle') }}</h2>
      <p>{{ t('home.summaryDescription') }}</p>
      <RouterLink to="/">{{ t('ui.backHome') }} →</RouterLink>
    </div>
    <div class="login-page">
      <div class="login-intro">
        <h1>{{ t('login.title') }}</h1>
        <p>{{ t('login.description') }}</p>
      </div>
      <WalletCard :title="t('login.walletTitle')" />
      <p class="login-note">{{ t('login.note') }}</p>
    </div>
  </section>
</template>
