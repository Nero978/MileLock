// Node's test runner loads modules without Vite.
const src = new URL('../src/', import.meta.url)

export function resolve(specifier, context, nextResolve) {
  const target = specifier.startsWith('@/') ? new URL(specifier.slice(2), src).href : specifier
  return nextResolve(target, context)
}
