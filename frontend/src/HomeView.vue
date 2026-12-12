<script setup>
import { Card } from 'tdesign-vue-next'
import { useI18n } from 'vue-i18n'
import { contractNames } from './workspace/contracts.js'
import { useDapp } from './workspace/useDapp.js'
import WalletCard from './workspace/WalletCard.vue'

const { t } = useI18n({ useScope: 'global' })
const { deployment, loadingDeployment } = useDapp()
</script>

<template>
  <section class="intro">
    <h1>{{ t('home.title') }}</h1>
    <p>{{ t('home.description') }}</p>
    <RouterLink class="workspace-link" to="/projects">{{ t('work.openWorkspace') }}</RouterLink>
  </section>
  <WalletCard />
  <Card :title="t('deployment.title')" class="deployment-card">
    <template v-if="deployment">
      <p v-if="deployment.release">
        {{ t('deployment.release', { version: deployment.release }) }}
      </p>
      <dl>
        <template v-for="name in contractNames" :key="name">
          <dt>{{ t(`deployment.contracts.${name}`) }}</dt>
          <dd class="wallet-address">
            <a
              :href="`https://sepolia.etherscan.io/address/${deployment.contracts[name]}`"
              target="_blank"
              rel="noopener noreferrer"
            >
              {{ deployment.contracts[name] }}
            </a>
          </dd>
        </template>
      </dl>
    </template>
    <p v-else role="status">
      {{ t(loadingDeployment ? 'deployment.loading' : 'deployment.unavailable') }}
    </p>
  </Card>
</template>
