<script setup>
import { useI18n } from 'vue-i18n'
const { t } = useI18n({ useScope: 'global' })
const steps = ['home.step1', 'home.step2', 'home.step3']
</script>
<template>
  <section id="how-it-works" class="landing-section process-section shell">
    <div class="section-heading">
      <h2>{{ t('home.stepsHeading') }}</h2>
    </div>
    <ol class="process-list">
      <li v-for="(step, index) in steps" :key="step">
        <span class="step-number">{{ index + 1 }}</span>
        <span>{{ t(step) }}</span>
      </li>
    </ol>
  </section>
</template>
