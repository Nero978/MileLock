export default {
  async fetch(request, env) {
    const incoming = new URL(request.url)
    if (incoming.pathname !== '/api' && !incoming.pathname.startsWith('/api/')) {
      return env.ASSETS.fetch(request)
    }

    if (!env.RENDER_API_ORIGIN) {
      return Response.json({ detail: 'API origin is not configured' }, { status: 503 })
    }

    const upstreamUrl = new URL(env.RENDER_API_ORIGIN)
    // Keep the configured origin even when the incoming path has repeated slashes.
    upstreamUrl.pathname = incoming.pathname
    upstreamUrl.search = incoming.search
    const upstream = await fetch(new Request(upstreamUrl, request), { redirect: 'manual' })
    const response = new Response(upstream.body, upstream)
    if (env.RELEASE_SHA) {
      response.headers.set('X-MileLock-Release-SHA', env.RELEASE_SHA)
    }
    return response
  },
}
