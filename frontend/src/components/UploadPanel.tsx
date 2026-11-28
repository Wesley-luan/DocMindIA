
import { useState, useRef } from 'react'
import { uploadDocument } from '../services/documentService'

function UploadPanel({ onUploaded }: { onUploaded?: () => void }) {
  const [dragging, setDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  async function handleUpload(file: File) {
    const allowedExtensions = ['.pdf', '.xlsx', '.xls', '.csv']
    const fileExt = '.' + file.name.toLowerCase().split('.').pop()

    if (!allowedExtensions.includes(fileExt)) {
      setError('Formato não suportado. Permitidos: PDF, Excel (.xlsx, .xls), CSV.')
      return
    }
    if (file.size > 10 * 1024 * 1024) {
      setError('O arquivo ultrapassa o limite de 10 MB.')
      return
    }

    setUploading(true)
    setError(null)
    setSuccess(false)

    try {
      await uploadDocument(file)
      setSuccess(true)
      onUploaded?.()
      setTimeout(() => setSuccess(false), 3000)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao enviar documento')
    } finally {
      setUploading(false)
    }
  }

  function handleFileSelect(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    if (file) handleUpload(file)
    event.target.value = ''
  }

  function handleDragOver(event: React.DragEvent) {
    event.preventDefault()
    setDragging(true)
  }

  function handleDragLeave(event: React.DragEvent) {
    event.preventDefault()
    setDragging(false)
  }

  function handleDrop(event: React.DragEvent) {
    event.preventDefault()
    setDragging(false)
    const file = event.dataTransfer.files[0]
    if (file) handleUpload(file)
  }

  function triggerFileInput() {
    fileInputRef.current?.click()
  }

  return (
    <div className="panel upload-panel">
      <div className="panel-heading">
        <div>
          <h3>Adicionar documentos</h3>
          <p>Envie PDFs, planilhas Excel ou CSV para análise.</p>
        </div>
        <span className="heading-icon">↑</span>
      </div>

      <div
        className={`upload-area ${dragging ? 'dragging' : ''}`}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.xlsx,.xls,.csv"
          onChange={handleFileSelect}
          style={{ display: 'none' }}
        />
        <div className="upload-icon">{dragging ? '✓' : '↑'}</div>
        <h4>{dragging ? 'Solte o arquivo aqui' : 'Envie seus documentos'}</h4>
        <p>
          Arraste seus arquivos até aqui ou clique para
          selecionar diretamente do computador.
        </p>
        <button
          className="secondary-button"
          onClick={triggerFileInput}
          disabled={uploading}
        >
          {uploading ? 'Enviando...' : 'Selecionar arquivos'}
        </button>
        <small>Formatos: PDF, Excel (.xlsx, .xls), CSV · Limite de 10 MB</small>
        {error && <div className="upload-error">{error}</div>}
        {success && <div className="upload-success">Documento enviado com sucesso!</div>}
      </div>
    </div>
  )
}

export default UploadPanel
