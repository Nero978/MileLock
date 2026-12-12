import { api } from './client.js'

export async function hashContent(kind, fields) {
  const { data } = await api.post('/content/hash', { kind, fields })
  return data
}

export async function listContentVersions(params) {
  const { data } = await api.get('/content/versions', { params, milelockAuth: true })
  return data
}

export async function createContentDraft(payload) {
  const { data } = await api.post('/content/versions', payload, { milelockAuth: true })
  return data
}

export async function confirmContentVersion(versionId, payload) {
  const { data } = await api.post(`/content/versions/${versionId}/confirm`, payload, {
    milelockAuth: true,
  })
  return data
}

export async function registerHashOnlyContent(payload) {
  const { data } = await api.post('/content/versions/hash-only', payload, { milelockAuth: true })
  return data
}

export async function listTerms(params) {
  const { data } = await api.get('/content/terms', { params, milelockAuth: true })
  return data
}

export async function listActivity(params) {
  const { data } = await api.get('/content/activity', { params, milelockAuth: true })
  return data
}
