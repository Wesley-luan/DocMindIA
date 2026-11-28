
import { apiRequest } from './api'

import type {
  ChatRequest,
  ChatResponse,
} from '../types/chat'

export interface Conversation {
  conversation_id: string
  title: string
  document_id: string | null
  created_at: string
  updated_at: string
}

export interface ConversationsResponse {
  conversations: Conversation[]
}

export interface Profile {
  id: string
  email: string
  name: string | null
  role: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface TokenUsage {
  used_today: number
  daily_limit: number
  remaining: number
  can_use: boolean
}

export interface UpdateProfileRequest {
  name?: string
  email?: string
}

export async function sendMessage(
  data: ChatRequest,
): Promise<ChatResponse> {
  return apiRequest<ChatResponse>('/chat/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  })
}

export async function getConversations(documentId?: string): Promise<ConversationsResponse> {
  const params = documentId ? `?document_id=${encodeURIComponent(documentId)}` : ''
  return apiRequest<ConversationsResponse>(`/chat/conversations${params}`)
}

export async function getProfile(): Promise<Profile> {
  return apiRequest<Profile>('/chat/profile')
}

export async function updateProfile(data: UpdateProfileRequest): Promise<Profile> {
  return apiRequest<Profile>('/chat/profile', {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  })
}

export async function getTokenUsage(): Promise<TokenUsage> {
  return apiRequest<TokenUsage>('/chat/profile/usage')
}

export interface SheetData {
  sheet_name: string
  page: number
  content: string
  rows: number
  columns: string[]
  dtypes: Record<string, string>
  json_data: Record<string, unknown>[]
  numeric_columns: string[]
  stats: Record<string, { min: number; max: number; mean: number; sum: number }>
}

export interface DocumentAnalytics {
  document_id: string
  filename: string
  sheets: SheetData[]
}

export async function getDocumentAnalytics(documentId: string): Promise<DocumentAnalytics> {
  return apiRequest<DocumentAnalytics>(`/documents/${documentId}/analytics`)
}

export interface ChatMessage {
  id: number
  role: 'user' | 'assistant'
  content: string
  created_at: string
}

export interface ConversationMessagesResponse {
  messages: ChatMessage[]
}

export async function getConversationMessages(conversationId: string): Promise<ConversationMessagesResponse> {
  return apiRequest<ConversationMessagesResponse>(`/chat/conversations/${conversationId}/messages`)
}

export async function deleteMessages(conversationId: string, messageIds: number[]): Promise<{ deleted: number; message_ids: number[] }> {
  return apiRequest<{ deleted: number; message_ids: number[] }>(`/chat/conversations/${conversationId}/messages`, {
    method: 'DELETE',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message_ids: messageIds }),
  })
}

export async function deleteMessage(conversationId: string, messageId: number): Promise<{ deleted: boolean; message_id: number }> {
  return apiRequest<{ deleted: boolean; message_id: number }>(`/chat/conversations/${conversationId}/messages/${messageId}`, {
    method: 'DELETE',
  })
}

export async function deleteConversation(conversationId: string): Promise<{ deleted: boolean; conversation_id: string }> {
  return apiRequest<{ deleted: boolean; conversation_id: string }>(`/chat/conversations/${conversationId}`, {
    method: 'DELETE',
  })
}

export interface StreamEvent {
  type: 'meta' | 'token' | 'done' | 'error' | 'agent_start' | 'agent_done'
  conversation_id?: string
  sources?: unknown[]
  content?: string
  answer?: string
  grounding?: { is_grounded: boolean; confidence_score: number }
  message?: string
  agent?: string
  count?: number
  context_chunks?: number
}

export interface MultiAgentRequest {
  question: string
  conversation_id?: string
  document_id?: string
  top_k?: number
  agents?: string[]
  fast_mode?: boolean
}

export async function sendMessageStream(
  data: ChatRequest,
  onToken: (token: string) => void,
  onMeta: (meta: { conversation_id: string; sources: unknown[] }) => void,
  onDone: (answer: string) => void,
  onError: (error: string) => void
): Promise<void> {
  const token = localStorage.getItem('docmind_access_token')
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }

  const response = await fetch(`${import.meta.env.DEV ? 'http://localhost:8000' : (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000')}/chat/stream`, {
    method: 'POST',
    headers,
    body: JSON.stringify(data),
  })

  if (!response.ok) {
    let message = `Erro na requisição: ${response.status}`
    try {
      const data = await response.json()
      if (typeof data.detail === 'string') message = data.detail
    } catch {
      // ignore parse error
    }
    onError(message)
    return
  }

  const reader = response.body?.getReader()
  const decoder = new TextDecoder()

  if (!reader) {
    onError('Stream não disponível')
    return
  }

  let buffer = ''

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const event: StreamEvent = JSON.parse(line.slice(6))
            switch (event.type) {
              case 'meta':
                onMeta({ conversation_id: event.conversation_id!, sources: event.sources! })
                break
              case 'token':
                onToken(event.content!)
                break
              case 'done':
                onDone(event.answer!)
                break
              case 'error':
                onError(event.message!)
                break
            }
          } catch {
            // Ignore parse errors
          }
        }
      }
    }
  } finally {
    reader.releaseLock()
  }
}

export async function sendMultiAgentStream(
  data: MultiAgentRequest,
  onToken: (token: string) => void,
  onMeta: (meta: { conversation_id: string; sources: unknown[] }) => void,
  onDone: (answer: string) => void,
  onError: (error: string) => void,
  onAgentEvent?: (event: StreamEvent) => void
): Promise<void> {
  const token = localStorage.getItem('docmind_access_token')
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }

  const response = await fetch(`${import.meta.env.DEV ? 'http://localhost:8000' : (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000')}/chat/multi-agent`, {
    method: 'POST',
    headers,
    body: JSON.stringify(data),
  })

  if (!response.ok) {
    let message = `Erro na requisição: ${response.status}`
    try {
      const data = await response.json()
      if (typeof data.detail === 'string') message = data.detail
    } catch {
      // ignore parse error
    }
    onError(message)
    return
  }

  const reader = response.body?.getReader()
  const decoder = new TextDecoder()

  if (!reader) {
    onError('Stream não disponível')
    return
  }

  let buffer = ''

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const event: StreamEvent = JSON.parse(line.slice(6))
            switch (event.type) {
              case 'meta':
                onMeta({ conversation_id: event.conversation_id!, sources: event.sources! })
                break
              case 'token':
                onToken(event.content!)
                break
              case 'done':
                onDone(event.answer!)
                break
              case 'error':
                onError(event.message!)
                break
              case 'agent_start':
              case 'agent_done':
                onAgentEvent?.(event)
                break
            }
          } catch {
            // Ignore parse errors
          }
        }
      }
    }
  } finally {
    reader.releaseLock()
  }
}

export interface MultiDocumentRequest {
  question: string
  document_ids: string[]
  top_k?: number
}

export interface MultiDocumentResult {
  document_id: string
  filename: string
  success: boolean
  answer?: string
  sources?: unknown[]
  grounding?: { is_grounded: boolean; confidence_score: number }
  tokens_used?: number
  error?: string
}

export async function sendMultiDocumentStream(
  data: MultiDocumentRequest,
  onDocumentDone: (result: MultiDocumentResult) => void,
  onError: (error: string) => void,
  onAllDone?: () => void
): Promise<void> {
  const token = localStorage.getItem('docmind_access_token')
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }

  const response = await fetch(`${import.meta.env.DEV ? 'http://localhost:8000' : (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000')}/chat/multi-document`, {
    method: 'POST',
    headers,
    body: JSON.stringify(data),
  })

  if (!response.ok) {
    let message = `Erro na requisição: ${response.status}`
    try {
      const data = await response.json()
      if (typeof data.detail === 'string') message = data.detail
    } catch {
      // ignore parse error
    }
    onError(message)
    return
  }

  const reader = response.body?.getReader()
  const decoder = new TextDecoder()

  if (!reader) {
    onError('Stream não disponível')
    return
  }

  let buffer = ''

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const event = JSON.parse(line.slice(6))
            switch (event.type) {
              case 'document_done':
                onDocumentDone({
                  document_id: event.document_id,
                  filename: event.filename,
                  success: true,
                  answer: event.answer,
                  sources: event.sources,
                  grounding: event.grounding,
                  tokens_used: event.tokens_used
                })
                break
              case 'document_error':
                onDocumentDone({
                  document_id: event.document_id,
                  filename: event.filename,
                  success: false,
                  error: event.error
                })
                break
              case 'error':
                onError(event.message)
                break
              case 'done':
                onAllDone?.()
                break
            }
          } catch {
            // Ignore parse errors
          }
        }
      }
    }
  } finally {
    reader.releaseLock()
  }
}
