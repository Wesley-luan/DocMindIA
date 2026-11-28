
import { apiRequest } from './api'

import type {
  DocumentsResponse,
  UploadDocumentResponse,
  DeleteDocumentResponse,
} from '../types/document.ts'

export async function getDocuments(): Promise<DocumentsResponse> {
  return apiRequest<DocumentsResponse>('/documents')
}

export async function uploadDocument(
  file: File,
  category?: string,
): Promise<UploadDocumentResponse> {
  const formData = new FormData()

  formData.append('file', file)
  if (category) {
    formData.append('category', category)
  }

  return apiRequest<UploadDocumentResponse>(
    '/documents/upload',
    {
      method: 'POST',
      body: formData,
    },
  )
}

export async function deleteDocument(
  documentId: string,
): Promise<DeleteDocumentResponse> {
  return apiRequest<DeleteDocumentResponse>(
    `/documents/${encodeURIComponent(documentId)}`,
    {
      method: 'DELETE',
    },
  )
}
