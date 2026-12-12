<script setup>
import { states } from '../../contracts/milelock.js'
defineProps({ state: { type: Number, required: true } })
</script>
<template>
  <t-tag
    :theme="state === states.disputed ? 'danger' : state === states.settled ? 'success' : 'primary'"
    variant="light"
    >{{ $t('work.states.' + state) }}</t-tag
  >
</template>
