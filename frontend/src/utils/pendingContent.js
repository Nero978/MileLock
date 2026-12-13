import { keccak256 } from 'ethers'

const prefix = 'milelock.pendingContent.'
export function pendingKey(item) {
  return prefix + [item.request.chain_id, item.author.toLowerCase(), item.id].join('.')
}
export function broadcast(item, sent, start) {
  return {
    ...item,
    start,
    nonce: sent.nonce,
    target: sent.to,
    dataHash: keccak256(sent.data),
    value: String(sent.value),
    request: { ...item.request, tx_hash: sent.hash },
  }
}
export function loadPending(storage) {
  const items = []
  for (let i = 0; i < storage.length; i++) {
    const key = storage.key(i)
    if (!key?.startsWith(prefix)) continue
    try {
      const item = JSON.parse(storage.getItem(key))
      if (Number.isSafeInteger(item.id) && item.request.tx_hash && pendingKey(item) === key)
        items.push(item)
    } catch {
      /* Ignore a malformed entry without losing the rest. */
    }
  }
  return items
}
export function belongsTo(item, chain, account, registry, project) {
  const context = item.request.terms ?? item.request.activity
  return (
    item.request.chain_id === Number(chain) &&
    item.author.toLowerCase() === account?.toLowerCase() &&
    context?.registry?.toLowerCase() === registry?.toLowerCase() &&
    context?.project_id === String(project)
  )
}

// Find the block where the sender's nonce advanced, even if the original
// transaction disappeared from the mempool while the tab was closed.
export async function resolveReceipt(provider, item) {
  const receipt = await provider.getTransactionReceipt(item.request.tx_hash)
  if (receipt || !Number.isInteger(item.nonce)) return receipt
  let low = item.start
  let high = await provider.getBlockNumber()
  if ((await provider.getTransactionCount(item.author, high)) <= item.nonce) return null
  while (low < high) {
    const mid = Math.floor((low + high) / 2)
    if ((await provider.getTransactionCount(item.author, mid)) > item.nonce) high = mid
    else low = mid + 1
  }
  const block = await provider.getBlock(high, true)
  const tx = block.prefetchedTransactions.find(
    (t) => t.from.toLowerCase() === item.author.toLowerCase() && t.nonce === item.nonce,
  )
  if (!tx) return null
  const mined = await provider.getTransactionReceipt(tx.hash)
  if (!mined) return null
  if (
    tx.to?.toLowerCase() !== item.target?.toLowerCase() ||
    keccak256(tx.data) !== item.dataHash ||
    String(tx.value) !== item.value
  )
    return { cancelled: true }
  return mined
}
