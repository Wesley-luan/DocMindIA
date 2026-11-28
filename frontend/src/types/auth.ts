export interface LoginRequest {
  email: string
  password: string
}

export interface RegisterRequest {
  email: string
  password: string
}

export interface AuthResponse {
  access_token: string
  refresh_token?: string
  token_type: string
}

export interface User {
  id: string
  email: string
  role: string
}