<script setup>
import { formatEther } from 'ethers'
defineProps({ value: { type: BigInt, required: true } })
</script>
<template>
  <span class="numeric amount">{{ formatEther(value) }} ETH</span>
</template>
<style scoped>
.amount {
  overflow-wrap: anywhere;
}
</style>
