<script setup>
defineProps({ id: { type: String, required: true }, name: { type: String, default: null } })
</script>
<template>
  <span class="project-title">
    <span v-if="name !== null" :title="name">{{ name.trim() || $t('ui.untitledProject') }}</span>
    <span class="numeric" :class="{ secondary: name !== null }">#{{ id }}</span>
  </span>
</template>
<style scoped>
.project-title {
  display: inline-flex;
  gap: 6px;
  align-items: baseline;
  flex-wrap: wrap;
  overflow-wrap: anywhere;
}
.secondary {
  font-size: 0.9em;
  color: var(--td-text-color-secondary);
}
</style>
