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

<style scoped>
.process-section {
  padding: clamp(1.5rem, 4vw, 3rem);
  background: var(--td-bg-color-secondarycontainer);
  border-radius: 1rem;
  box-sizing: border-box;
}
.process-list {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1.5rem;
  padding: 0;
  margin: 1.5rem 0 0;
  list-style: none;
}
.process-list li {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  line-height: 1.6;
}
.step-number {
  display: grid;
  flex: 0 0 2rem;
  height: 2rem;
  place-items: center;
  color: var(--td-text-color-anti);
  background: var(--td-brand-color);
  border-radius: 50%;
  font-weight: 700;
}

@media (max-width: 768px) {
  .process-section {
    padding: 2.5rem 1.25rem;
  }
}

@media (max-width: 44rem) {
  .process-list {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
