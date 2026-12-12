<script setup>
import PageHeader from '@/components/common/PageHeader.vue'
import ProfileCard from '@/components/profile/ProfileCard.vue'
import WalletInfoCard from '@/components/profile/WalletInfoCard.vue'
import { sessionUser } from '@/api/session.js'
</script>
<template>
  <PageHeader :title="$t('profile.title')" />
  <div class="profile">
    <ProfileCard v-if="sessionUser" :key="sessionUser.id" :user="sessionUser" />
    <WalletInfoCard />
  </div>
</template>
<style scoped>
.profile {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  max-width: 64rem;
  gap: 16px;
}
</style>
