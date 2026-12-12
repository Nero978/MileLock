export function dateFromUnixSeconds(timestamp) {
  return new Date(Number(timestamp) * 1000)
}

export function formatUnixSeconds(timestamp, locale) {
  const date = dateFromUnixSeconds(timestamp)
  return Number.isNaN(date.getTime()) ? String(timestamp) : date.toLocaleString(locale)
}
