
import { useState, useEffect, Suspense, lazy } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Sidebar from './components/Sidebar'
import Topbar from './components/Topbar'
import { logout, getToken, verifyToken } from './services/authService'
import { getProfile } from './services/chatService'
import ErrorBoundary from './components/ErrorBoundary'
import './App.css'

const Dashboard = lazy(() => import('./pages/Dashboard'))
const Documents = lazy(() => import('./pages/Documents'))
const Assistant = lazy(() => import('./pages/Assistant'))
const Login = lazy(() => import('./pages/Login'))
const Profile = lazy(() => import('./pages/Profile'))
const Analytics = lazy(() => import('./pages/Analytics'))
const AboutMe = lazy(() => import('./pages/AboutMe'))

interface User {
  email: string
  name?: string
}

function ProtectedLayout() {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function loadUser() {
      const valid = await verifyToken()
      if (!valid) {
        setLoading(false)
        return
      }
      const token = getToken()
      if (token) {
        try {
          const payload = JSON.parse(atob(token.split('.')[1]))
          const email = payload.sub || payload.email || 'Usuário'

          try {
            const profile = await getProfile()
            setUser({ email, name: profile.name || undefined })
          } catch {
            setUser({ email })
          }
        } catch {
          setUser({ email: 'Usuário' })
        }
      }
      setLoading(false)
    }
    loadUser()
  }, [])

  if (loading) {
    return <div className="loading-screen">Carregando...</div>
  }

  if (!user) {
    return <Navigate to="/login" replace />
  }

  function handleLogout() {
    logout()
    window.location.href = '/login'
  }

  return (
    <div className="app-layout">
      <Sidebar
        user={user}
        onLogout={handleLogout}
      />

      <main className="main-content">
        <Topbar user={user} />
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="documents" element={<Documents />} />
          <Route path="assistant" element={<Assistant />} />
          <Route path="profile" element={<Profile />} />
          <Route path="analytics" element={<Analytics />} />
          <Route path="about" element={<AboutMe />} />
        </Routes>
      </main>
    </div>
  )
}

function LoadingFallback() {
  return <div className="loading-screen">Carregando...</div>
}

function App() {
  return (
    <BrowserRouter>
      <ErrorBoundary>
        <Suspense fallback={<LoadingFallback />}>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route element={<ProtectedLayout />}>
              <Route path="/" element={<Dashboard />} />
              <Route path="documents" element={<Documents />} />
              <Route path="assistant" element={<Assistant />} />
              <Route path="profile" element={<Profile />} />
              <Route path="analytics" element={<Analytics />} />
              <Route path="about" element={<AboutMe />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </Suspense>
      </ErrorBoundary>
    </BrowserRouter>
  )
}

export default App
