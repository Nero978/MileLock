<script setup>
defineProps({ title: { type: String, required: true } })
</script>
<template>
  <header class="page-header">
    <t-title level="h1">{{ title }}</t-title><slot />
  </header>
</template>
<style scoped>
.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-block: clamp(20px, 3vw, 36px) 24px;
}
.page-header :deep(h1.t-typography) {
  margin: 0;
  font-size: clamp(24px, 3vw, 32px);
  line-height: 1.35;
}
</style>
