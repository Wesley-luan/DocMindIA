
import { useLocation } from 'react-router-dom'

interface TopbarProps {
  user: { email: string; name?: string } | null
}

function Topbar({ user }: TopbarProps) {
  const location = useLocation()
  const displayName = user?.name || user?.email || 'Usuário'
  const avatarChar = displayName.charAt(0).toUpperCase()

  function getPageTitle(path: string) {
    const pages: Record<string, string> = {
      '/': 'Visão geral',
      '/documents': 'Documentos',
      '/assistant': 'Assistente IA',
      '/analytics': 'Analytics',
      '/profile': 'Perfil',
      '/about': 'Sobre Mim',
    }
    for (const [route, title] of Object.entries(pages)) {
      if (route === '/') {
        if (path === '/') return title
      } else if (path.startsWith(route)) {
        return title
      }
    }
    return 'DocMind IA'
  }

  return (
    <header className="topbar">
      <div className="breadcrumb">
        Workspace <span>/</span> {getPageTitle(location.pathname)}
      </div>

      <div className="topbar-right">
        <span className="status-indicator">
          <span></span> Sistema operacional
        </span>

        <div className="avatar" title={displayName}>
          {avatarChar}
        </div>
      </div>
    </header>
  )
}

export default Topbar
