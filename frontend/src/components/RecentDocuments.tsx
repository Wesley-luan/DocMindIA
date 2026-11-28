
import { useEffect, useState } from 'react'
import { getDocuments } from '../services/documentService'
import type { Document } from '../types/document'

interface RecentDocumentsProps {
  onViewAll: () => void
}

function RecentDocuments({ onViewAll }: RecentDocumentsProps) {
  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function loadDocuments() {
      try {
        setLoading(true)
        const response = await getDocuments()
        // Ordena por mais recente (assumindo que o backend retorna ordenado)
        setDocuments(response.documents.slice(0, 5))
      } catch {
        // Silenciosamente falha - UI mostra estado vazio
      } finally {
        setLoading(false)
      }
    }
    loadDocuments()
  }, [onViewAll])

  function formatDate(dateString?: string) {
    if (!dateString) return 'Data desconhecida'
    const date = new Date(dateString)
    if (isNaN(date.getTime())) return 'Data inválida'
    const today = new Date()
    const yesterday = new Date(today)
    yesterday.setDate(yesterday.getDate() - 1)

    if (date.toDateString() === today.toDateString()) return 'Hoje'
    if (date.toDateString() === yesterday.toDateString()) return 'Ontem'

    return date.toLocaleDateString('pt-BR', { day: '2-digit', month: 'short', year: '2-digit' })
  }

  return (
    <section className="panel documents-panel">
      <div className="panel-heading">
        <div>
          <h3>Documentos recentes</h3>
          <p>Acompanhe os últimos arquivos adicionados.</p>
        </div>

        <button className="text-button" onClick={onViewAll}>
          Ver todos →
        </button>
      </div>

      <div className="document-list">
        {loading ? (
          <div className="loading-documents">Carregando...</div>
        ) : documents.length === 0 ? (
          <div className="no-documents">
            <p>Nenhum documento enviado ainda.</p>
            <small>Use o painel "Adicionar documentos" para começar.</small>
          </div>
        ) : (
          documents.map((document) => (
            <div className="document-row" key={document.document_id}>
              <div className="pdf-icon">PDF</div>

              <div className="document-info">
                <strong>{document.filename ?? 'Documento sem nome'}</strong>
                <span>{document.pages_count} páginas · {document.chunks_count} trechos</span>
              </div>

              <span className="document-date">
                {document.uploaded_at ? formatDate(document.uploaded_at) : 'Recente'}
              </span>
              <span className="document-status">Indexado</span>

              <button className="more-button" aria-label="Mais opções">
                ···
              </button>
            </div>
          ))
        )}
      </div>
    </section>
  )
}

export default RecentDocuments
