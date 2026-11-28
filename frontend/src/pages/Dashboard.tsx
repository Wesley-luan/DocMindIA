
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { getTokenUsage } from '../services/chatService'
import StatsCards from '../components/StatsCards'
import UploadPanel from '../components/UploadPanel'
import AssistantPanel from '../components/AssistantPanel'
import RecentDocuments from '../components/RecentDocuments'

interface TokenUsage {
  used_today: number
  daily_limit: number
  remaining: number
  can_use: boolean
}

function Dashboard() {
  const navigate = useNavigate()
  const [tokenUsage, setTokenUsage] = useState<TokenUsage | null>(null)

  useEffect(() => {
    async function loadTokenUsage() {
      try {
        const usage = await getTokenUsage()
        setTokenUsage(usage)
      } catch {
        // Silenciosamente falha
      }
    }
    loadTokenUsage()
  }, [])

  function formatNumber(num: number) {
    return num.toLocaleString('pt-BR')
  }

  function getUsagePercentage() {
    if (!tokenUsage) return 0
    return (tokenUsage.used_today / tokenUsage.daily_limit) * 100
  }

  return (
    <div className="dashboard">
      <section className="welcome-section">
        <div>
          <span className="eyebrow">SEU ESPAÇO INTELIGENTE</span>
          <h1>Bem-vindo ao DocMind IA</h1>
          <p>
            Organize seus documentos e transforme informações
            em conhecimento.
          </p>
        </div>

        <button className="primary-button" onClick={() => navigate('/documents')}>
          <span>+</span> Novo documento
        </button>
      </section>

      <StatsCards />

      {tokenUsage && (
        <section className="token-usage-section">
          <div className="token-usage-card">
            <div className="token-usage-header">
              <h3>Uso de Tokens Hoje</h3>
              <span className="token-usage-status">
                {tokenUsage.can_use ? 'Disponível' : 'Limite atingido'}
              </span>
            </div>
            <div className="token-usage-bar">
              <div
                className="token-usage-fill"
                style={{ width: `${getUsagePercentage()}%` }}
              ></div>
            </div>
            <div className="token-usage-stats">
              <div className="token-stat">
                <span className="token-stat-label">Usados hoje</span>
                <span className="token-stat-value">{formatNumber(tokenUsage.used_today)}</span>
              </div>
              <div className="token-stat">
                <span className="token-stat-label">Limite diário</span>
                <span className="token-stat-value">{formatNumber(tokenUsage.daily_limit)}</span>
              </div>
              <div className="token-stat">
                <span className="token-stat-label">Restante</span>
                <span className="token-stat-value">{formatNumber(tokenUsage.remaining)}</span>
              </div>
            </div>
          </div>
        </section>
      )}

      <section className="content-grid">
        <UploadPanel onUploaded={() => window.location.reload()} />

        <AssistantPanel
          onAccessAssistant={() => navigate('/assistant')}
        />
      </section>

      <RecentDocuments
        onViewAll={() => navigate('/documents')}
      />

      <footer className="footer">
        DocMind IA <span>·</span> Sua inteligência documental.
      </footer>
    </div>
  )
}

export default Dashboard
