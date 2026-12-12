import { api } from './client.js'

function path(chainId, registryAddress, projectId) {
  return `/projects/${chainId}/${registryAddress}/${projectId}`
}

export async function getProjectProfile(chainId, registryAddress, projectId) {
  const { data } = await api.get(path(chainId, registryAddress, projectId), {
    milelockAuth: true,
  })
  return data
}

export async function listProjects(chainId, registryAddress, params, signal) {
  const { data } = await api.get(`/projects/${chainId}/${registryAddress}`, {
    params,
    milelockAuth: true,
    signal,
  })
  return data
}

export async function getProjectProfiles(chainId, registryAddress, projectIds, signal) {
  const { data } = await api.post(
    `/projects/${chainId}/${registryAddress}/profiles/batch`,
    { project_ids: projectIds },
    { milelockAuth: true, signal },
  )
  return data
}

export async function saveProjectProfile(chainId, registryAddress, projectId, payload) {
  const { data } = await api.put(path(chainId, registryAddress, projectId), payload, {
    milelockAuth: true,
  })
  return data
}

export async function getProjectTimeline(
  chainId,
  registryAddress,
  projectId,
  before,
  refresh = true,
) {
  const { data } = await api.get(path(chainId, registryAddress, projectId) + '/timeline', {
    milelockAuth: true,
    params: { before, refresh },
  })
  return data
}
