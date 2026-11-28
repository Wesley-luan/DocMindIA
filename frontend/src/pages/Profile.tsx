import { useEffect, useState } from 'react'
import { getProfile, updateProfile, getTokenUsage } from '../services/chatService'

interface Profile {
  id: string
  email: string
  name: string | null
  role: string
  is_active: boolean
  created_at: string
  updated_at: string
}

interface TokenUsage {
  used_today: number
  daily_limit: number
  remaining: number
  can_use: boolean
}

function Profile() {
  const [profile, setProfile] = useState<Profile | null>(null)
  const [tokenUsage, setTokenUsage] = useState<TokenUsage | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)

  const [name, setName] = useState('')
  const [email, setEmail] = useState('')

  useEffect(() => {
    async function loadData() {
      try {
        setLoading(true)
        const [profileRes, usageRes] = await Promise.all([
          getProfile(),
          getTokenUsage()
        ])
        setProfile(profileRes)
        setTokenUsage(usageRes)
        setName(profileRes.name ?? '')
        setEmail(profileRes.email)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Erro ao carregar perfil')
      } finally {
        setLoading(false)
      }
    }
    loadData()
  }, [])

  async function handleSave(event: React.FormEvent) {
    event.preventDefault()
    setSaving(true)
    setError(null)
    setSuccess(null)

    try {
      const updated = await updateProfile({ name: name || undefined, email: email || undefined })
      setProfile(updated)
      setSuccess('Perfil atualizado com sucesso!')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao atualizar perfil')
    } finally {
      setSaving(false)
    }
  }

  function formatDate(dateString: string) {
    const date = new Date(dateString)
    return date.toLocaleDateString('pt-BR', { day: '2-digit', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit' })
  }

  function formatNumber(num: number) {
    return num.toLocaleString('pt-BR')
  }

  if (loading) {
    return (
      <div className="profile-layout">
        <div className="profile-loading">Carregando...</div>
      </div>
    )
  }

  return (
    <div className="profile-layout">
      <div className="profile-container">
        <header className="profile-header">
          <div className="profile-avatar">
            {profile?.name?.[0]?.toUpperCase() ?? profile?.email?.[0]?.toUpperCase() ?? 'U'}
          </div>
          <div className="profile-title">
            <h1>Meu Perfil</h1>
            <p>Gerencie suas informações e acompanhe seu uso</p>
          </div>
        </header>

        {error && <div className="alert alert-error">{error}</div>}
        {success && <div className="alert alert-success">{success}</div>}

        <section className="profile-section">
          <h2>Informações Pessoais</h2>
          <form onSubmit={handleSave} className="profile-form">
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="name">Nome</label>
                <input
                  id="name"
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Seu nome"
                  disabled={saving}
                />
              </div>

              <div className="form-group">
                <label htmlFor="email">Email</label>
                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="seu@email.com"
                  disabled={saving}
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>Função</label>
                <input type="text" value={profile?.role ?? 'user'} disabled />
              </div>

              <div className="form-group">
                <label>Status</label>
                <input type="text" value={profile?.is_active ? 'Ativo' : 'Inativo'} disabled />
              </div>
            </div>

            <div className="form-actions">
              <button type="submit" disabled={saving} className="btn-primary">
                {saving ? 'Salvando...' : 'Salvar Alterações'}
              </button>
            </div>
          </form>
        </section>

        <section className="profile-section">
          <h2>Uso de Tokens (Hoje)</h2>
          <div className="token-usage-card">
            <div className="token-usage-bar">
              <div
                className="token-usage-fill"
                style={{ width: `${tokenUsage ? (tokenUsage.used_today / tokenUsage.daily_limit) * 100 : 0}%` }}
              ></div>
            </div>
            <div className="token-usage-stats">
              <div className="token-stat">
                <span className="token-stat-label">Usados hoje</span>
                <span className="token-stat-value">{formatNumber(tokenUsage?.used_today ?? 0)}</span>
              </div>
              <div className="token-stat">
                <span className="token-stat-label">Limite diário</span>
                <span className="token-stat-value">{formatNumber(tokenUsage?.daily_limit ?? 50000)}</span>
              </div>
              <div className="token-stat">
                <span className="token-stat-label">Restante</span>
                <span className="token-stat-value">{formatNumber(tokenUsage?.remaining ?? 50000)}</span>
              </div>
            </div>
            <p className="token-usage-note">
              O limite é resetado diariamente à meia-noite. Cada consulta ao assistente consome tokens
              baseada na complexidade da resposta.
            </p>
          </div>
        </section>

        <section className="profile-section">
          <h2>Informações da Conta</h2>
          <div className="account-info">
            <div className="account-info-item">
              <span className="account-info-label">ID do Usuário</span>
              <span className="account-info-value">{profile?.id}</span>
            </div>
            <div className="account-info-item">
              <span className="account-info-label">Conta criada em</span>
              <span className="account-info-value">{profile?.created_at ? formatDate(profile.created_at) : '-'}</span>
            </div>
            <div className="account-info-item">
              <span className="account-info-label">Última atualização</span>
              <span className="account-info-value">{profile?.updated_at ? formatDate(profile.updated_at) : '-'}</span>
            </div>
          </div>
        </section>
      </div>
    </div>
  )
}

export default Profile