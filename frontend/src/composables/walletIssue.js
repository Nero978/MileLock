export function getWalletIssue({ ready, account, onSepolia, matchesSession }) {
  if (!ready) return null
  if (!account) return 'connect'
  if (!onSepolia) return 'network'
  if (!matchesSession) return 'account'
  return null
}
