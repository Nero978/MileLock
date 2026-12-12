import { api } from './client.js'

export async function searchUsers(query, signal) {
  const { data } = await api.post('/users/search', { query }, { milelockAuth: true, signal })
  return data
}

export async function updateNickname(nickname) {
  const { data } = await api.patch('/users/me', { nickname }, { milelockAuth: true })
  return data
}

export async function requestEmailCode(email) {
  const { data } = await api.post('/users/me/email/code', { email }, { milelockAuth: true })
  return data
}

export async function verifyEmail(email, code, signature) {
  const { data } = await api.post(
    '/users/me/email/verify',
    { email, code, signature },
    { milelockAuth: true },
  )
  return data
}
