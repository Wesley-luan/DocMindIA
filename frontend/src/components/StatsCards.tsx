
import { useEffect, useState } from 'react'
import { getDocuments } from '../services/documentService'
import type { DocumentsResponse } from '../types/document'

interface StatsCardsProps {
  documentCount?: number
}

function StatsCards({ documentCount = 0 }: StatsCardsProps) {
  const [stats, setStats] = useState({
    documents: documentCount,
    queries: 0,
    status: 'Online' as 'Online' | 'Offline'
  })

  useEffect(() => {
    async function loadStats() {
      try {
        const response: DocumentsResponse = await getDocuments()
        setStats(prev => ({
          ...prev,
          documents: response.total
        }))
      } catch {
        setStats(prev => ({ ...prev, status: 'Offline' }))
      }
    }
    loadStats()
  }, [documentCount])

  return (
    <section className="stats-grid">
      <div className="stat-card">
        <div className="stat-icon purple">▤</div>
        <span>Documentos indexados</span>
        <strong>{stats.documents}</strong>
        <small>Documentos disponíveis</small>
      </div>

      <div className="stat-card">
        <div className="stat-icon blue">✧</div>
        <span>Consultas realizadas</span>
        <strong>{stats.queries}</strong>
        <small>Perguntas ao assistente</small>
      </div>

      <div className="stat-card">
        <div className="stat-icon green">✓</div>
        <span>Status do sistema</span>
        <strong className="online-text">{stats.status}</strong>
        <small>Backend disponível</small>
      </div>
    </section>
  )
}

export default StatsCards
