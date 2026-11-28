
export interface Document {
  document_id: string
  filename: string | null
  chunks_count: number
  pages_count: number
  embedding_provider: string | null
  embedding_model: string | null
  uploaded_at?: string
  file_type?: string
  category?: string
}

export interface DocumentsResponse {
  documents: Document[]
  total: number
}

export interface UploadDocumentResponse {
  document_id: string
  filename: string
  file_type?: string
  status: 'indexed' | 'already_exists'
  total_pages?: number
  total_rows?: number
  total_characters?: number
  chunks_count?: number
  collection_name?: string
  embedding_provider?: string
  embedding_model?: string
}

export interface DeleteDocumentResponse {
  document_id: string
  deleted_chunks: number
  status: 'deleted'
}
