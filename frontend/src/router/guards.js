function safeRedirect(value) {
  return typeof value === 'string' && value.startsWith('/') && !value.startsWith('//')
    ? value
    : '/dashboard'
}

export function createAuthGuard(getAuthSession) {
  return async (to) => {
    if (!to.meta.requiresAuth && to.name !== 'login') return true

    try {
      const session = await getAuthSession()
      if (session?.address) {
        return to.name === 'login' ? safeRedirect(to.query.redirect) : true
      }
      if (to.meta.requiresAuth) {
        return { name: 'login', query: { redirect: to.fullPath } }
      }
    } catch {
      if (to.meta.requiresAuth) {
        return {
          name: 'login',
          query: { redirect: to.fullPath, authError: 'unavailable' },
        }
      }
    }
    return true
  }
}
