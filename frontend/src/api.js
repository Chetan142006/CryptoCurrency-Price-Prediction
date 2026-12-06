const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export async function api(path, options = {}) {
  let response
  try {
    response = await fetch(`${API_URL}${path}`, {
      credentials: 'include',
      ...options,
      headers: { ...(options.body ? { 'Content-Type': 'application/json' } : {}), ...options.headers },
    })
  } catch {
    throw new Error('Cannot reach the backend. Make sure the API is running on localhost:8000.')
  }
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith('/api/auth/')) window.dispatchEvent(new Event('session-expired'))
    const data = await response.json().catch(() => ({}))
    const message = typeof data.detail === 'string' ? data.detail : 'Please check your details and try again.'
    const error = new Error(message)
    error.status = response.status
    throw error
  }
  return response.json()
}

export const post = (path, body = {}) => api(path, { method: 'POST', body: JSON.stringify(body) })
