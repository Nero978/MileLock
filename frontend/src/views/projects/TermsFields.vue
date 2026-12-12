<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

defineProps({ change: Boolean })
const terms = defineModel({ type: Object, required: true })
const { t } = useI18n({ useScope: 'global' })
const requiredRule = computed(() => [{ required: true, message: t('form.required') }])
</script>

<template>
  <t-form-item v-if="change" :label="t('terms.reason')" name="reason" :rules="requiredRule"
    ><t-textarea v-model="terms.reason" maxlength="1000"
  /></t-form-item>
  <t-form-item v-else :label="t('terms.name')" name="name" :rules="requiredRule"
    ><t-input v-model="terms.name" maxlength="120"
  /></t-form-item>
  <t-row :gutter="16"
    ><t-col :span="12" :md="6">
      <t-form-item :label="t('work.amount')" name="amount" :rules="requiredRule">
        <t-input
          v-model="terms.amount"
          maxlength="80"
          :input-props="{ inputmode: 'decimal' }"
          placeholder="0.01"
        />
      </t-form-item> </t-col
    ><t-col :span="12" :md="6"
      ><t-form-item :label="t('work.deadline')" name="dueAt" :rules="requiredRule">
        <t-date-picker
          v-model="terms.dueAt"
          enable-time-picker
          format="YYYY-MM-DD HH:mm"
          value-type="Date"
        />
      </t-form-item> </t-col
  ></t-row>
  <t-form-item :label="t('terms.scope')" name="scope" :rules="requiredRule">
    <t-textarea v-model="terms.scope" :autosize="{ minRows: 2, maxRows: 4 }" maxlength="1000" />
  </t-form-item>
  <t-form-item :label="t('terms.acceptance')" name="acceptance" :rules="requiredRule">
    <t-textarea
      v-model="terms.acceptance"
      maxlength="2000"
      :autosize="{ minRows: 2, maxRows: 5 }"
    />
  </t-form-item>
  <t-form-item :label="t('terms.links')" name="links"
    ><t-textarea v-model="terms.links" maxlength="2000" :autosize="{ minRows: 1, maxRows: 4 }"
  /></t-form-item>
</template>
