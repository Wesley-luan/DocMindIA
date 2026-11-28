import { Component, type ErrorInfo, type ReactNode } from 'react'

interface Props {
  children: ReactNode
  fallback?: ReactNode
}

interface State {
  hasError: boolean
  error: Error | null
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, error: null }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo): void {
    console.error('[ErrorBoundary] Caught error:', error, errorInfo)
  }

  render(): ReactNode {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return this.props.fallback
      }
      return (
        <div className="error-fallback" role="alert">
          <div className="error-icon">⚠</div>
          <h2>Algo deu errado</h2>
          <p>Ocorreu um erro inesperado. Tente recarregar a página.</p>
          <details style={{ marginTop: '16px', textAlign: 'left', maxWidth: '500px', margin: '16px auto 0' }}>
            <summary style={{ cursor: 'pointer', color: '#666' }}>Detalhes técnicos</summary>
            <pre style={{ background: '#f5f5f5', padding: '12px', borderRadius: '8px', overflow: 'auto', fontSize: '11px', marginTop: '8px' }}>
              {this.state.error?.message}
              {this.state.error?.stack}
            </pre>
          </details>
          <button
            className="primary-button"
            onClick={() => window.location.reload()}
            style={{ marginTop: '16px' }}
          >
            Recarregar página
          </button>
        </div>
      )
    }
    return this.props.children
  }
}

export default ErrorBoundary