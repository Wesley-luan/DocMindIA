import { apiRequest } from './api'

import type {
  LoginRequest,
  RegisterRequest,
  AuthResponse,
} from '../types/auth'

const TOKEN_KEY = 'docmind_access_token'
const REFRESH_KEY = 'docmind_refresh_token'

export async function login(data: LoginRequest): Promise<AuthResponse> {
  const response = await apiRequest<AuthResponse>('/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })

  localStorage.setItem(TOKEN_KEY, response.access_token)
  if (response.refresh_token) {
    localStorage.setItem(REFRESH_KEY, response.refresh_token)
  }
  return response
}

export async function register(data: RegisterRequest): Promise<AuthResponse> {
  const response = await apiRequest<AuthResponse>('/auth/register', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })

  localStorage.setItem(TOKEN_KEY, response.access_token)
  if (response.refresh_token) {
    localStorage.setItem(REFRESH_KEY, response.refresh_token)
  }
  return response
}

export async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = localStorage.getItem(REFRESH_KEY)
  if (!refreshToken) return null

  try {
    console.log('[Auth] Attempting token refresh...')
    const response = await apiRequest<AuthResponse>('/auth/refresh', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refreshToken }),
    })

    console.log('[Auth] Refresh response:', { hasAccess: !!response.access_token, hasRefresh: !!response.refresh_token })
    localStorage.setItem(TOKEN_KEY, response.access_token)
    if (response.refresh_token) {
      localStorage.setItem(REFRESH_KEY, response.refresh_token)
    }
    return response.access_token
  } catch (err) {
    console.error('[Auth] Refresh failed:', err)
    logout()
    return null
  }
}

export function logout(): void {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(REFRESH_KEY)
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function isAuthenticated(): boolean {
  return !!getToken()
}

export async function verifyToken(): Promise<boolean> {
  const token = getToken()
  if (!token) return false

  try {
    const { apiRequest } = await import('./api')
    await apiRequest('/chat/profile/usage', { method: 'GET' })
    return true
  } catch {
    logout()
    return false
  }
}

export function getAuthHeaders(): Record<string, string> {
  const token = getToken()
  return token ? { Authorization: `Bearer ${token}` } : {}
}