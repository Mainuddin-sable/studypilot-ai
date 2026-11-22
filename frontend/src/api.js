const API_BASE = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

export class ApiError extends Error {
  constructor(message, status, code) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

async function request(path, options = {}) {
  let response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      credentials: 'include',
      headers: {
        ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
        ...options.headers,
      },
    })
  } catch {
    throw new ApiError('The StudyPilot API could not be reached. Check that the backend is running.', 0, 'network_error')
  }

  if (response.status === 204) return null
  const payload = await response.json().catch(() => ({}))
  if (!response.ok) {
    const error = payload?.error || payload?.detail || {}
    throw new ApiError(error.message || 'Something went wrong. Please try again.', response.status, error.code)
  }
  return payload
}

export const api = {
  me: () => request('/api/v1/auth/me'),
  register: (email, password) => request('/api/v1/auth/register', { method: 'POST', body: JSON.stringify({ email, password }) }),
  login: (email, password) => request('/api/v1/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  logout: () => request('/api/v1/auth/logout', { method: 'POST' }),
  documents: () => request('/api/v1/documents'),
  upload: (file) => {
    const body = new FormData()
    body.append('file', file)
    return request('/api/v1/documents', { method: 'POST', body })
  },
  deleteDocument: (filename) => request(`/api/v1/documents/${encodeURIComponent(filename)}`, { method: 'DELETE' }),
  ask: (question) => request('/api/v1/assistant/questions', { method: 'POST', body: JSON.stringify({ question, n_results: 3 }) }),
  createQuiz: (topic, num_questions) => request('/api/v1/quizzes', { method: 'POST', body: JSON.stringify({ topic, num_questions }) }),
  submitQuiz: (quizId, answers) => request(`/api/v1/quizzes/${encodeURIComponent(quizId)}/submissions`, { method: 'POST', body: JSON.stringify({ answers }) }),
}
