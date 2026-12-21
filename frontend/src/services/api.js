/**
 * Shared Axios instance.
 * Relative URL => requests go through the Vite dev proxy (dev) or nginx
 * (production), so the browser never needs to know the backend host.
 */
import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    // Normalize error payloads to the backend's {detail, code} envelope.
    const envelope = error.response?.data
    if (envelope?.detail) {
      return Promise.reject({
        message: envelope.detail,
        code: envelope.code,
        status: error.response.status,
      })
    }
    return Promise.reject({
      message: error.message || 'Network error',
      code: 'network_error',
      status: 0,
    })
  },
)

export default api
