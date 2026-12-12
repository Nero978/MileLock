<script setup>
import { DatePicker, FormItem, Input, Textarea } from 'tdesign-vue-next'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const terms = defineModel({ type: Object, required: true })
const { t } = useI18n({ useScope: 'global' })
const requiredRule = computed(() => [{ required: true, message: t('form.required') }])
</script>

<template>
  <div class="form-columns">
    <FormItem :label="t('work.amount')" name="amount" :rules="requiredRule">
      <Input
        v-model="terms.amount"
        maxlength="80"
        :input-props="{ inputmode: 'decimal' }"
        placeholder="0.01"
      />
    </FormItem>
    <FormItem :label="t('work.deadline')" name="dueAt" :rules="requiredRule">
      <DatePicker
        v-model="terms.dueAt"
        enable-time-picker
        format="YYYY-MM-DD HH:mm"
        value-type="Date"
      />
    </FormItem>
  </div>
  <FormItem :label="t('work.scope')" name="scope" :rules="requiredRule">
    <Textarea v-model="terms.scope" :autosize="{ minRows: 2, maxRows: 4 }" maxlength="1000" />
  </FormItem>
</template>
