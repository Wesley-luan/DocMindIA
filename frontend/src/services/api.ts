
// Em desenvolvimento, chama backend direto (CORS configurado)
// Em produção, usa VITE_API_URL
const API_BASE_URL =
  import.meta.env.DEV ? 'http://localhost:8000' : (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000')

function getAuthHeaders(): Record<string, string> {
  const token = localStorage.getItem('docmind_access_token')
  return token ? { Authorization: `Bearer ${token}` } : {}
}

async function refreshTokenAndRetry<T>(path: string, options: RequestInit): Promise<T> {
  console.log('[API] Token expired, attempting refresh...')
  const { refreshAccessToken } = await import('./authService')
  const newToken = await refreshAccessToken()
  if (!newToken) throw new Error('Sessão expirada. Faça login novamente.')

  const authHeaders = getAuthHeaders()
  const headers: Record<string, string> = {
    ...authHeaders,
    ...(options.headers as Record<string, string>),
  }
  // Don't set Content-Type for FormData - browser sets it with boundary
  if (options.body instanceof FormData) {
    delete headers['Content-Type']
  }

  console.log('[API] Retry after refresh:', path)
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  })

  if (!response.ok) {
    let message = `Erro na requisição: ${response.status}`
    try {
      const data = await response.json()
      if (typeof data.detail === 'string') message = data.detail
    } catch {
      // ignore parse error
    }
    throw new Error(message)
  }

  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const authHeaders = getAuthHeaders()
  const headers: Record<string, string> = {
    ...authHeaders,
    ...(options.headers as Record<string, string>),
  }
  // Don't set Content-Type for FormData - browser sets it with boundary
  if (options.body instanceof FormData) {
    delete headers['Content-Type']
  }

  console.log(`[API] ${options.method || 'GET'} ${path}`, { hasAuth: !!authHeaders.Authorization })

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  })

  console.log(`[API] Response:`, response.status, response.statusText)

  // Don't auto-refresh on auth endpoints (login/register/refresh)
  const isAuthEndpoint = path.startsWith('/auth/')

  if (response.status === 401 && !isAuthEndpoint) {
    return refreshTokenAndRetry(path, options)
  }

  if (!response.ok) {
    let message = `Erro na requisição: ${response.status}`
    try {
      const data = await response.json()
      if (typeof data.detail === 'string') message = data.detail
    } catch {
      // ignore parse error
    }
    throw new Error(message)
  }

  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}
