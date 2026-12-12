import axios from 'axios'

export const api = axios.create({ baseURL: '/api', allowAbsoluteUrls: false, timeout: 30000 })
