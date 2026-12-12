import { api } from './client.js'

export async function searchUsers(query, signal) {
  const { data } = await api.post('/users/search', { query }, { milelockAuth: true, signal })
  return data
}
