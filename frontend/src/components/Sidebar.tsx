
import { useLocation } from 'react-router-dom'

interface SidebarProps {
  user: { email: string; name?: string } | null
  onLogout: () => void
}

function Sidebar({ user, onLogout }: SidebarProps) {
  const location = useLocation()
  const navigation = [
    { name: 'Visão geral', icon: '⌂', path: '/' },
    { name: 'Documentos', icon: '▤', path: '/documents' },
    { name: 'Assistente IA', icon: '✧', path: '/assistant' },
    { name: 'Analytics', icon: '📊', path: '/analytics' },
    { name: 'Perfil', icon: '☷', path: '/profile' },
    { name: 'Sobre Mim', icon: '☺', path: '/about' },
  ]

  function isActive(path: string) {
    if (path === '/') return location.pathname === '/'
    return location.pathname.startsWith(path)
  }

  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-icon">📄</div>
        <div>
          <h2>DocMind<span> IA</span></h2>
          <p>Inteligência documental</p>
        </div>
      </div>

      <div className="nav-section">
        <span className="nav-label">MENU PRINCIPAL</span>

        {navigation.map((item) => (
          <button
            key={item.name}
            className={`nav-item ${isActive(item.path) ? 'active' : ''}`}
            onClick={() => window.location.href = item.path}
          >
            <span className="nav-icon">{item.icon}</span>
            {item.name}
          </button>
        ))}
      </div>

      <div className="sidebar-bottom">
        <button className="nav-item" onClick={onLogout}>
          <span className="nav-icon">⌘</span>
          Sair
        </button>

        <div className="user-profile">
          <div className="avatar">
            {user?.name?.[0]?.toUpperCase() ?? user?.email?.[0]?.toUpperCase() ?? 'U'}
          </div>
          <div>
            <strong>{user?.name || user?.email || 'Usuário'}</strong>
            <span>Conta pessoal</span>
          </div>
        </div>
      </div>
    </aside>
  )
}

export default Sidebar
