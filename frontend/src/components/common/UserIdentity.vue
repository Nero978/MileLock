<script setup>
import { computed, ref, watch } from 'vue'
import { sessionUser } from '@/api/session.js'
import { searchUsers } from '@/api/users.js'
import { shortAddress } from '@/utils/address.js'
import UserAvatar from './UserAvatar.vue'
import WalletAddress from './WalletAddress.vue'

const props = defineProps({
  address: { type: String, required: true },
  roleLabel: { type: String, default: '' },
  nickname: { type: String, default: '' },
  lookup: { type: Boolean, default: true },
})
const resolvedNickname = ref('')
const loading = ref(false)
const displayName = computed(() =>
  resolvedNickname.value &&
  resolvedNickname.value.toLowerCase() !== shortAddress(props.address).toLowerCase()
    ? resolvedNickname.value
    : '',
)
watch(
  [() => props.address, sessionUser, () => props.nickname, () => props.lookup],
  async ([address, user, providedNickname, lookup], _, onCleanup) => {
    resolvedNickname.value = providedNickname
    loading.value = false
    if (!lookup || !user) return
    const target = address.toLowerCase()
    if (user.wallet_address.toLowerCase() === target) {
      resolvedNickname.value = user.nickname
      return
    }
    const controller = new AbortController()
    onCleanup(() => controller.abort())
    loading.value = true
    try {
      const users = await searchUsers(address, controller.signal)
      const match = users.find((candidate) => candidate.wallet_address.toLowerCase() === target)
      if (!controller.signal.aborted) resolvedNickname.value = match?.nickname
    } catch {
      // A wallet can participate before it has a MileLock profile.
    } finally {
      if (!controller.signal.aborted) loading.value = false
    }
  },
  { immediate: true },
)
</script>
<template>
  <div class="identity">
    <UserAvatar :address="address" />
    <div class="info">
      <div class="name">
        <t-tag v-if="roleLabel" size="small" variant="light">{{ roleLabel }}</t-tag>
        <t-loading v-if="loading" size="small" />
        <strong v-else-if="displayName">{{ displayName }}</strong>
      </div>
      <WalletAddress :address="address" />
    </div>
  </div>
</template>
<style scoped>
.identity,
.name {
  display: flex;
  align-items: center;
  gap: 12px;
}
.identity {
  min-width: 0;
}
.info {
  min-width: 0;
  overflow-wrap: anywhere;
}
.name {
  gap: 6px;
  flex-wrap: wrap;
}
</style>
