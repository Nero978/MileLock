<script setup>
import { ref, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { sessionUser } from '@/api/session.js'
import UserAvatar from '@/components/common/UserAvatar.vue'
import WalletAddress from '@/components/common/WalletAddress.vue'
import EditNicknameDialog from './EditNicknameDialog.vue'
import EditEmailDialog from './EditEmailDialog.vue'
const props = defineProps({ user: { type: Object, required: true } })
const { t, locale } = useI18n()
const rename = ref(false)
const email = ref(false)
const masked = computed(() => {
  if (!props.user.email) return t('profile.missing')
  const [name, domain] = props.user.email.split('@')
  return name.slice(0, 2) + '***@' + domain
})
function saved(user) {
  if (sessionUser.value?.id !== user.id) return
  sessionUser.value = user
  MessagePlugin.success(t('profile.saved'))
}
</script>
<template>
  <t-card :title="t('profile.basic')">
    <t-space align="center" size="medium"
      ><UserAvatar :address="user.wallet_address" size="56px" />
      <div>
        <strong>{{ user.nickname }}</strong><br /><WalletAddress
          :address="user.wallet_address"
        /></div
    ></t-space>
    <t-divider />
    <div class="row">
      <span>{{ t('profile.nickname') }}</span>
      <div>{{ user.nickname }}</div>
      <t-button variant="text" theme="primary" @click="rename = true">{{ t('ui.edit') }}</t-button>
    </div>
    <div class="row">
      <span>{{ t('profile.email') }}</span>
      <div>
        {{ masked }}
        <t-tag
          v-if="user.email"
          size="small"
          :theme="user.email_verified_at ? 'success' : 'warning'"
          >{{ t(user.email_verified_at ? 'profile.verified' : 'profile.unverified') }}</t-tag
        >
      </div>
      <t-button variant="text" theme="primary" @click="email = true">{{
        t(user.email_verified_at ? 'ui.edit' : 'profile.bind')
      }}</t-button>
    </div>
    <div class="row">
      <span>{{ t('profile.registered') }}</span>
      <div class="numeric">{{ new Date(user.created_at * 1000).toLocaleString(locale) }}</div>
    </div>
  </t-card>
  <EditNicknameDialog v-model="rename" :nickname="user.nickname" @saved="saved" />
  <EditEmailDialog v-model="email" :verified="!!user.email_verified_at" @saved="saved" />
</template>
<style scoped>
strong {
  font-size: 20px;
  overflow-wrap: anywhere;
}
.row {
  display: grid;
  grid-template-columns: minmax(80px, 22%) minmax(0, 1fr) auto;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  overflow-wrap: anywhere;
}
.row > span {
  color: var(--td-text-color-secondary);
}
@media (max-width: 480px) {
  .row {
    grid-template-columns: minmax(0, 1fr) auto;
    padding: 8px 0;
    gap: 4px;
  }
  .row > span {
    grid-column: 1/-1;
  }
}
</style>
