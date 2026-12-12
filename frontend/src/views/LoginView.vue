<script setup>
import { Link, MessagePlugin, Text } from 'tdesign-vue-next'
import { computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import WalletCard from '../components/common/WalletCard.vue'
import { useDapp } from '../composables/useDapp.js'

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
      <p class="eyebrow"><Text strong theme="secondary">MILELOCK · SEPOLIA</Text></p>
      <h2>{{ t('home.summaryTitle') }}</h2>
      <p>{{ t('home.summaryDescription') }}</p>
      <RouterLink v-slot="{ href, navigate }" to="/" custom>
        <Link theme="primary" :href="href" @click="navigate">{{ t('ui.backHome') }}</Link>
      </RouterLink>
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

<style scoped>
.auth-page {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 4rem;
  align-items: center;
  padding: 5rem max(2rem, calc((100vw - 1100px) / 2));
  background:
    linear-gradient(rgb(255 255 255 / 72%), rgb(255 255 255 / 88%)),
    url('../assets/images/login.png') center / cover;
  min-height: 70svh;
  box-sizing: border-box;
}
html[theme-mode='dark'] .auth-page {
  background-image:
    linear-gradient(rgb(12 17 27 / 86%), rgb(12 17 27 / 94%)), url('../assets/images/login.png');
}
.auth-story h2 {
  font-size: clamp(2rem, 4vw, 3.5rem);
  line-height: 1.15;
  letter-spacing: -0.04em;
  margin-block: 1.25rem;
}
.auth-story > p {
  color: var(--td-text-color-secondary);
  line-height: 1.8;
}
.login-page {
  width: 100%;
  max-width: 30rem;
  margin: 0;
  min-width: 0;
}
.login-page :deep(.t-card) {
  border-radius: var(--td-radius-extraLarge);
  box-shadow: var(--td-shadow-2);
}
.login-intro {
  margin-bottom: 1.5rem;
  text-align: left;
}
.login-intro h1 {
  margin-bottom: 0.5rem;
  font-size: 1.75rem;
}

.login-intro p,
.login-note {
  color: var(--td-text-color-secondary);
  line-height: 1.6;
}
.login-note {
  margin-top: 1rem;
  text-align: center;
  font-size: 0.875rem;
}

@media (max-width: 768px) {
  .auth-page {
    grid-template-columns: minmax(0, 1fr);
    padding: 2.5rem 1rem;
    gap: 2rem;
  }
  .auth-story {
    max-width: 30rem;
    margin: auto;
  }
  .auth-story h2 {
    font-size: 2rem;
  }
  .login-page {
    margin: auto;
  }
}
</style>
