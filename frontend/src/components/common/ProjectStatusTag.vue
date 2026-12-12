<script setup>
defineProps({ accepted: Boolean })
</script>
<template>
  <t-tag :theme="accepted ? 'success' : 'warning'" variant="light">{{
    $t(accepted ? 'work.accepted' : 'work.awaitingAcceptance')
  }}</t-tag>
</template>
