<script setup>
import { computed } from 'vue'
import { timelineEvent } from './timelineEvent.js'

const props = defineProps({
  eventKind: { type: Function, required: true },
  records: { type: Array, required: true },
  rowKey: { type: String, required: true },
})
const steps = computed(() =>
  // Reverse the presentation only. Version and settlement checks rely on the source order.
  props.records.map((record) => ({ record, ...timelineEvent(props.eventKind(record)) })).reverse(),
)
</script>

<template>
  <t-steps v-if="records.length" class="record-steps" layout="vertical" readonly :current="0">
    <t-step-item
      v-for="({ record, dot, theme }, index) in steps"
      :key="String(record[rowKey])"
      :icon="dot"
    >
      <slot :record="record" :theme="theme" :previous="steps[index - 1]?.record" />
    </t-step-item>
  </t-steps>
</template>

<style scoped>
.record-steps {
  width: 100%;
  min-width: 0;
}
.record-steps :deep(.t-steps-item__icon) {
  display: grid;
  place-items: center;
  flex: 0 0 22px;
  height: 24px;
  margin-right: 10px;
}
.record-steps.t-steps--vertical :deep(.t-steps-item:not(:last-child)::before) {
  top: 28px;
  bottom: 4px;
  left: 10.5px;
  border-right: 1px solid var(--td-component-border);
}
.record-steps :deep(.t-steps-item:last-child) {
  padding-bottom: 0;
}

.record-steps :deep(.t-steps-item) {
  margin-right: 0;
  flex: none;
}
.record-steps :deep(.t-steps-item:not(:last-child)) {
  padding-bottom: 24px;
}
.record-steps :deep(.t-steps-item__inner) {
  width: 100%;
}
.record-steps :deep(.t-steps-item__content) {
  flex: 1;
  min-width: 0;
}
.record-steps :deep(.t-steps-item__title:empty) {
  display: none;
}
.record-steps :deep(.t-steps-item__description) {
  color: var(--td-text-color-primary);
  margin: 0;
}
</style>
