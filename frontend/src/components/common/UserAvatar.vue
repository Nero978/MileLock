<script setup>
import { computed } from 'vue'
const props = defineProps({
  address: { type: String, required: true },
  size: { type: String, default: '40px' },
})
const hue = computed(() => parseInt(props.address.slice(-6), 16) % 360)
</script>
<template>
  <t-avatar
    shape="circle"
    :size="size"
    :style="{ backgroundColor: 'hsl(' + hue + ' 60% 38%)', color: 'white' }"
    >{{ address.slice(2, 4).toUpperCase() }}</t-avatar
  >
</template>
