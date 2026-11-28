export interface ChatRequest {
  question: string
  document_id?: string
  top_k?: number
  conversation_id?: string
  fast_mode?: boolean
}

export interface ChatSource {
  filename: string
  page: number | string
  chunk_index: number
  distance: number
  content: string
}

export interface ChatResponse {
  conversation_id: string
  question: string
  answer: string
  sources: ChatSource[]
  retrieved_chunks: number
  grounding?: {
    is_grounded: boolean
    confidence_score: number
    unsupported_claims_count: number
    has_citations: boolean
  }
  model?: string
  tokens_used?: number
  user_id?: string
}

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