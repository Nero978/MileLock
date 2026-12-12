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

export async function saveProjectProfile(chainId, registryAddress, projectId, payload) {
  const { data } = await api.put(path(chainId, registryAddress, projectId), payload, {
    milelockAuth: true,
  })
  return data
}
