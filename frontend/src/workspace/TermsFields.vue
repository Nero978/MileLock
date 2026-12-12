<script setup>
import { useI18n } from 'vue-i18n'

const terms = defineModel({ type: Object, required: true })
const { t } = useI18n({ useScope: 'global' })
</script>

<template>
  <div class="form-columns">
    <label>
      <span>{{ t('work.amount') }}</span>
      <input
        v-model="terms.amount"
        inputmode="decimal"
        required
        maxlength="80"
        placeholder="0.01"
      />
    </label>
    <label>
      <span>{{ t('work.deadline') }}</span>
      <input v-model="terms.dueAt" type="datetime-local" required />
    </label>
  </div>
  <label>
    <span>{{ t('work.scope') }}</span>
    <textarea v-model="terms.scope" required maxlength="1000" rows="2" />
  </label>
</template>
