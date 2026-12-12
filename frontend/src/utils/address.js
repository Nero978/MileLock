import { MessagePlugin } from 'tdesign-vue-next/es/message/index.mjs'
export function shortAddress(address) {
  return address.slice(0, 6) + '…' + address.slice(-4)
}
export async function copyAddress(address, t) {
  try {
    await navigator.clipboard.writeText(address)
    MessagePlugin.success(t('ui.copied'))
  } catch {
    MessagePlugin.warning(t('ui.clipboard'))
  }
}
