import { isError } from 'ethers'

export async function waitForWithdrawal(sent) {
  try {
    return await sent.wait(1)
  } catch (error) {
    if (!isError(error, 'TRANSACTION_REPLACED') || error.cancelled || error.receipt?.status !== 1)
      throw error
    return error.receipt
  }
}

// A wallet executor may succeed even when an inner call did not pay out.
export function hasWithdrawal(receipt, escrow, account) {
  const topic = escrow.interface.getEvent('Withdrawal').topicHash
  return (
    receipt.status === 1 &&
    receipt.logs.some((log) => {
      if (
        log.removed ||
        log.address.toLowerCase() !== escrow.target.toLowerCase() ||
        log.topics[0] !== topic
      )
        return false
      const { account: recipient, amount } = escrow.interface.parseLog(log).args
      return recipient.toLowerCase() === account.toLowerCase() && amount > 0n
    })
  )
}

// Local calendar dates, with an exclusive upper bound even on DST transitions.
export function fundFilters(kind, project, start, end) {
  const params = {}
  if (kind) params.kind = kind
  if (project) params.project_id = project
  if (start) params.since = new Date(start + 'T00:00:00').getTime() / 1000
  if (end) {
    const date = new Date(end + 'T00:00:00')
    params.until = date.setDate(date.getDate() + 1) / 1000
  }
  return params
}
