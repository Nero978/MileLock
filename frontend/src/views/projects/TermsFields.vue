<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const terms = defineModel({ type: Object, required: true })
const { t } = useI18n({ useScope: 'global' })
const requiredRule = computed(() => [{ required: true, message: t('form.required') }])
</script>

<template>
  <div class="form-columns">
    <t-form-item :label="t('work.amount')" name="amount" :rules="requiredRule">
      <t-input
        v-model="terms.amount"
        maxlength="80"
        :input-props="{ inputmode: 'decimal' }"
        placeholder="0.01"
      />
    </t-form-item>
    <t-form-item :label="t('work.deadline')" name="dueAt" :rules="requiredRule">
      <t-date-picker
        v-model="terms.dueAt"
        class="numeric"
        enable-time-picker
        format="YYYY-MM-DD HH:mm"
        value-type="Date"
      />
    </t-form-item>
  </div>
  <t-form-item :label="t('work.scope')" name="scope" :rules="requiredRule">
    <t-textarea v-model="terms.scope" :autosize="{ minRows: 2, maxRows: 4 }" maxlength="1000" />
  </t-form-item>
</template>
