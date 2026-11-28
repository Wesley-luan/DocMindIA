import { useEffect, useState } from 'react'
import { getDocuments, uploadDocument, deleteDocument } from '../services/documentService'
import type { Document } from '../types/document.ts'

const DOCUMENT_CATEGORIES = [
  { value: 'holerite', label: 'Holerite' },
  { value: 'contrato', label: 'Contrato' },
  { value: 'extrato_bancario', label: 'Extrato Bancário' },
  { value: 'nota_fiscal', label: 'Nota Fiscal' },
  { value: 'relatorio', label: 'Relatório' },
  { value: 'outro', label: 'Outro' },
]

function getFileIcon(fileType?: string): string {
  switch (fileType?.toLowerCase()) {
    case 'xlsx':
    case 'xls':
    case 'excel':
      return '📊'
    case 'csv':
      return '📋'
    case 'pdf':
    default:
      return '📄'
  }
}

function getFileTypeLabel(fileType?: string): string {
  switch (fileType?.toLowerCase()) {
    case 'xlsx':
    case 'xls':
    case 'excel':
      return 'EXCEL'
    case 'csv':
      return 'CSV'
    case 'pdf':
    default:
      return 'PDF'
  }
}

function Documents() {
  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedCategory, setSelectedCategory] = useState('outro')
  const [viewMode, setViewMode] = useState<'list' | 'grid'>('list')
  const [sortBy, setSortBy] = useState<'date' | 'name' | 'type'>('date')
  const [groupBy, setGroupBy] = useState<'type' | 'category' | 'none'>('type')
  const [expandedGroups, setExpandedGroups] = useState<Set<string>>(new Set())


  async function handleDelete(documentId: string) {
    const confirmed = window.confirm(
        'Tem certeza que deseja excluir este documento?',
      )

      if (!confirmed) return

      try {
        setError(null)

        await deleteDocument(documentId)

        await loadDocuments()
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : 'Não foi possível excluir o documento.',
        )
      }
    }

  async function loadDocuments() {
    try {
      setLoading(true)
      setError(null)

      const response = await getDocuments()
        console.log('DOCUMENTOS RECEBIDOS:', response)
      setDocuments(response.documents)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Não foi possível carregar os documentos.',
      )
    } finally {
      setLoading(false)
    }
  }

  async function handleUpload(
  event: React.ChangeEvent<HTMLInputElement>,
    ) {
      const file = event.target.files?.[0]

      if (!file) return

      try {
        setError(null)

        const response = await uploadDocument(file, selectedCategory)

        alert(
          response.status === 'already_exists'
            ? 'Este documento já está cadastrado.'
            : 'Documento enviado e indexado com sucesso!',
        )

        await loadDocuments()
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : 'Não foi possível enviar o documento.',
        )
      } finally {
        event.target.value = ''
      }
    }

    useEffect(() => {
      loadDocuments()
    }, [])

  // Group documents
  const groupedDocs = (() => {
    if (groupBy === 'none') return { 'Todos': documents }

    const groups: Record<string, Document[]> = {}
    documents.forEach(doc => {
      let key = 'Outros'
      if (groupBy === 'type') {
        key = getFileTypeLabel(doc.file_type)
      } else if (groupBy === 'category') {
        key = DOCUMENT_CATEGORIES.find(c => c.value === doc.category)?.label ?? doc.category ?? 'Outros'
      }
      if (!groups[key]) groups[key] = []
      groups[key].push(doc)
    })
    return groups
  })()

  // Sort within groups
  Object.values(groupedDocs).forEach(group => {
    group.sort((a, b) => {
      switch (sortBy) {
        case 'name':
          return (a.filename ?? '').localeCompare(b.filename ?? '')
        case 'type':
          return (a.file_type ?? '').localeCompare(b.file_type ?? '')
        case 'date':
        default:
          return new Date(b.uploaded_at ?? 0).getTime() - new Date(a.uploaded_at ?? 0).getTime()
      }
    })
  })

  function toggleGroup(groupName: string) {
    setExpandedGroups(prev => {
      const next = new Set(prev)
      if (next.has(groupName)) next.delete(groupName)
      else next.add(groupName)
      return next
    })
  }

  return (
    <div className="dashboard">
      <section className="welcome-section">
        <div>
          <span className="eyebrow">BIBLIOTECA DOCUMENTAL</span>
          <h1>Meus documentos</h1>
          <p>
            Gerencie seus arquivos e consulte os documentos
            indexados no DocMind AI.
          </p>
        </div>

        <label className="primary-button">
          <span>+</span> Adicionar documento
            <input
                type="file"
                accept=".pdf,.xlsx,.xls,.csv"
                onChange={handleUpload}
                hidden
              />
        </label>

        <select
          className="category-select"
          value={selectedCategory}
          onChange={(e) => setSelectedCategory(e.target.value)}
          aria-label="Categoria do documento"
        >
          {DOCUMENT_CATEGORIES.map((cat) => (
            <option key={cat.value} value={cat.value}>
              {cat.label}
            </option>
          ))}
        </select>
      </section>

      <section className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon purple">▤</div>
          <span>Total de documentos</span>
          <strong>{documents.length}</strong>
          <small>Arquivos cadastrados</small>
        </div>

        <div className="stat-card">
          <div className="stat-icon blue">✓</div>
          <span>Documentos indexados</span>
          <strong>{documents.length}</strong>
          <small>Prontos para consulta</small>
        </div>

        <div className="stat-card">
          <div className="stat-icon green">↑</div>
          <span>Formatos suportados</span>
          <strong>PDF, Excel, CSV</strong>
          <small>Limite de 10 MB por arquivo</small>
        </div>
      </section>

      <section className="panel documents-panel">
        <div className="panel-heading">
          <div>
            <h3>Todos os documentos</h3>
            <p>Seus arquivos indexados no DocMind AI.</p>
          </div>
          <div className="document-toolbar">
            <div className="toolbar-group">
              <label>
                Agrupar:
                <select value={groupBy} onChange={e => setGroupBy(e.target.value as 'type' | 'category' | 'none')}>
                  <option value="type">Por tipo</option>
                  <option value="category">Por categoria</option>
                  <option value="none">Sem agrupamento</option>
                </select>
              </label>
              <label>
                Ordenar:
                <select value={sortBy} onChange={e => setSortBy(e.target.value as 'date' | 'name' | 'type')}>
                  <option value="data">Por data</option>
                  <option value="name">Por nome</option>
                  <option value="type">Por tipo</option>
                </select>
              </label>
            </div>
            <div className="toolbar-group">
              <label>
                Visualizar:
                <select value={viewMode} onChange={e => setViewMode(e.target.value as 'list' | 'grid')}>
                  <option value="list">Lista</option>
                  <option value="grid">Grade</option>
                </select>
              </label>
            </div>
          </div>
        </div>

        <div className="upload-area">
          {loading && <p>Carregando documentos...</p>}

          {!loading && error && (
            <p>{error}</p>
          )}

          {!loading && !error && documents.length === 0 && (
            <>
              <div className="upload-icon">▤</div>
              <h4>Nenhum documento encontrado</h4>
              <p>
                Quando você enviar seus PDFs, poderá visualizar,
                gerenciar e consultar seus documentos por aqui.
              </p>
            </>
          )}

          {!loading && !error && documents.length > 0 && (
            <>
              {groupBy !== 'none' ? (
                Object.entries(groupedDocs).map(([groupName, docs]) => (
                  <div key={groupName} className="document-group">
                    <button
                      className="group-header"
                      onClick={() => toggleGroup(groupName)}
                    >
                      <span className="group-icon">
                        {expandedGroups.has(groupName) ? '▼' : '▶'}
                      </span>
                      <span className="group-title">{groupName}</span>
                      <span className="group-count">{docs.length} documento(s)</span>
                    </button>
                    {expandedGroups.has(groupName) && (
                      <div className={`document-group-content ${viewMode}`}>
                        {docs.map((document) => (
                          <DocumentItem
                            key={document.document_id}
                            document={document}
                            viewMode={viewMode}
                            onDelete={handleDelete}
                          />
                        ))}
                      </div>
                    )}
                  </div>
                ))
              ) : (
                <div className={`document-group-content ${viewMode}`}>
                  {documents.map((document) => (
                    <DocumentItem
                      key={document.document_id}
                      document={document}
                      viewMode={viewMode}
                      onDelete={handleDelete}
                    />
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      </section>

      <footer className="footer">
        DocMind AI <span>·</span> Sua inteligência documental.
      </footer>
    </div>
  )
}

// DocumentItem component
function DocumentItem({ document, viewMode, onDelete }: {
  document: Document
  viewMode: 'list' | 'grid'
  onDelete: (id: string) => void
}) {
  const icon = getFileIcon(document.file_type)
  const typeLabel = getFileTypeLabel(document.file_type)
  const categoryLabel = document.category
    ? DOCUMENT_CATEGORIES.find(c => c.value === document.category)?.label ?? document.category
    : null

  return (
    <div className={`document-item ${viewMode}`}>
      <div className="document-icon">{icon}</div>
      <div className="document-info">
        <div className="document-title-row">
          <h4 className="document-filename">{document.filename ?? 'Documento sem nome'}</h4>
          <span className="document-type">{typeLabel}</span>
          {categoryLabel && <span className="document-category">{categoryLabel}</span>}
        </div>
        <p className="document-meta">
          {document.pages_count} página(s) · {document.chunks_count} trechos
          {document.uploaded_at && ` · ${new Date(document.uploaded_at).toLocaleDateString('pt-BR')}`}
        </p>
      </div>
      <button className="delete-button" onClick={() => onDelete(document.document_id)}>
        Excluir
      </button>
    </div>
  )
}

export default Documents
