import assert from 'node:assert/strict'
import test from 'node:test'
import worker from '../worker/index.js'

test('serves the SPA through the static assets binding', async () => {
  const request = new Request('https://milelock.example/status')
  const response = await worker.fetch(request, {
    ASSETS: {
      fetch(actualRequest) {
        assert.equal(actualRequest, request)
        return new Response('<title>MileLock</title>')
      },
    },
  })
  assert.equal(await response.text(), '<title>MileLock</title>')
})

test('proxies API requests to the configured Render origin', async (t) => {
  t.mock.method(globalThis, 'fetch', async (request, options) => {
    assert.equal(request.url, 'https://milelock-api.example/api//other.example/health?detail=1')
    assert.equal(request.method, 'POST')
    assert.equal(request.headers.get('content-type'), 'text/plain')
    assert.equal(await request.text(), 'payload')
    assert.equal(options.redirect, 'manual')
    return Response.json({ status: 'ok' }, { status: 202 })
  })
  const response = await worker.fetch(
    new Request('https://milelock.example/api//other.example/health?detail=1', {
      method: 'POST',
      headers: { 'content-type': 'text/plain' },
      body: 'payload',
    }),
    { RENDER_API_ORIGIN: 'https://milelock-api.example', RELEASE_SHA: 'release-sha' },
  )
  assert.equal(response.status, 202)
  assert.equal(response.headers.get('x-milelock-release-sha'), 'release-sha')
  assert.deepEqual(await response.json(), { status: 'ok' })
})

test('reports an unavailable API when the Render origin is missing', async () => {
  const response = await worker.fetch(new Request('https://milelock.example/api/health'), {})
  assert.equal(response.status, 503)
})
